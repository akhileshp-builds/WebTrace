import hashlib
import json
import re
from typing import Any, Dict, List
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import trafilatura
from bs4 import BeautifulSoup

from content_intelligence.models import ContentAnalysis, ExtractedPageContent
from security.url_security_service import URLSecurityError, safe_http_get, validate_url_safety
from websites.models import TrackedPath


def compute_simhash(text: str) -> str:
    """Compute a 64-bit SimHash hex digest over 3-character/word tokens for near-duplicate matching."""
    tokens = re.findall(r'[a-z0-9]{2,}', (text or '').lower())
    if not tokens:
        return '0' * 16
    v = [0] * 64
    for tok in tokens:
        h = int(hashlib.md5(tok.encode('utf-8')).hexdigest()[:16], 16)
        for i in range(64):
            bit = 1 if (h & (1 << i)) else -1
            v[i] += bit
    fingerprint = 0
    for i in range(64):
        if v[i] > 0:
            fingerprint |= (1 << i)
    return f'{fingerprint:016x}'


def _needs_js_rendering(html: str, extracted_text: str) -> bool:
    if len(extracted_text.split()) >= 40:
        return False
    lower = (html or '').lower()
    return any(marker in lower for marker in ('id="root"', 'id="app"', 'id="__next"', '__nuxt'))


def _fetch_rendered_html_playwright(url: str) -> str:
    validated = validate_url_safety(url, resolve_dns=True)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()

        def _guard(route):
            req_url = route.request.url
            if req_url.startswith(('http://', 'https://')):
                try:
                    validate_url_safety(req_url, resolve_dns=False)
                except URLSecurityError:
                    route.abort()
                    return
            route.continue_()

        page.route('**/*', _guard)
        page.goto(validated, wait_until='domcontentloaded', timeout=20000)
        try:
            page.wait_for_load_state('networkidle', timeout=5000)
        except Exception:
            pass
        html = page.content()
        ctx.close()
        browser.close()
    return html


def extract_main_content_from_html(html: str, url: str) -> Dict[str, Any]:
    """
    Extract clean main content & SEO/trust metadata from HTML using Trafilatura + BeautifulSoup,
    removing navigation, footer, ads, and scripts.
    """
    soup = BeautifulSoup(html or '', 'lxml')

    title = (soup.title.string or '').strip()[:500] if soup.title and soup.title.string else ''
    desc_tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
    meta_description = (desc_tag.get('content') or '').strip()[:1000] if desc_tag else ''
    canon_tag = soup.find('link', attrs={'rel': 'canonical'})
    canonical_url = (canon_tag.get('href') or '').strip()[:2048] if canon_tag else ''
    robots_tag = soup.find('meta', attrs={'name': re.compile(r'^robots$', re.I)})
    robots_meta = (robots_tag.get('content') or '').strip()[:255] if robots_tag else ''

    # Dates
    published_at = ''
    modified_at = ''
    for attr in ('article:published_time', 'datePublished', 'pubdate'):
        tag = soup.find('meta', attrs={'property': attr}) or soup.find('meta', attrs={'name': attr})
        if tag and tag.get('content'):
            published_at = tag['content'].strip()[:64]
            break
    for attr in ('article:modified_time', 'dateModified', 'lastmod'):
        tag = soup.find('meta', attrs={'property': attr}) or soup.find('meta', attrs={'name': attr})
        if tag and tag.get('content'):
            modified_at = tag['content'].strip()[:64]
            break

    # Structured data
    structured_data: List[str] = []
    for script in soup.find_all('script', attrs={'type': re.compile(r'application/ld\+json', re.I)}):
        try:
            data = json.loads((script.string or script.get_text() or '').strip())
            items = data if isinstance(data, list) else [data]
            for it in items:
                if isinstance(it, dict) and it.get('@type'):
                    structured_data.append(str(it['@type']))
        except Exception:
            continue

    # Links & Images before stripping nav/footer
    parsed_host = (urlparse(url).hostname or '').lower()
    internal_links = 0
    external_links = 0
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
            continue
        h = (urlparse(href).hostname or '').lower()
        if not h or h == parsed_host:
            internal_links += 1
        else:
            external_links += 1

    imgs = soup.find_all('img')
    images_total = len(imgs)
    images_missing_alt = sum(1 for im in imgs if not (im.get('alt') or '').strip())

    # Strip boilerplate layout elements
    for tag in soup(['script', 'style', 'noscript', 'svg', 'nav', 'footer', 'header', 'aside']):
        tag.decompose()
    for ad in soup.find_all(attrs={'class': re.compile(r'(cookie|banner|advert|promo|sidebar|menu|nav)', re.I)}):
        ad.decompose()

    headings = {
        'h1': [' '.join(h.get_text(' ', strip=True).split())[:250] for h in soup.find_all('h1') if h.get_text(strip=True)],
        'h2': [' '.join(h.get_text(' ', strip=True).split())[:250] for h in soup.find_all('h2') if h.get_text(strip=True)],
        'h3': [' '.join(h.get_text(' ', strip=True).split())[:250] for h in soup.find_all('h3') if h.get_text(strip=True)],
    }

    # Prefer Trafilatura for main article/body text; fallback to cleaned BS4 paragraphs
    trafilatura_text = ''
    try:
        trafilatura_text = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=True,
            favor_precision=True,
        ) or ''
    except Exception:
        trafilatura_text = ''

    bs_paragraphs = [
        ' '.join(p.get_text(' ', strip=True).split())
        for p in soup.find_all(['p', 'li'])
        if len(p.get_text(strip=True).split()) >= 4
    ]

    if len(trafilatura_text.split()) >= 25:
        main_text = trafilatura_text.strip()
        paragraphs = [ln.strip() for ln in main_text.splitlines() if len(ln.strip().split()) >= 4]
        if not paragraphs:
            paragraphs = bs_paragraphs
    else:
        paragraphs = bs_paragraphs
        main_text = '\n'.join(paragraphs) if paragraphs else ' '.join(soup.get_text(' ', strip=True).split())

    main_text = main_text[:150000]
    normalized_for_hash = re.sub(r'\s+', ' ', main_text.lower()).strip()
    content_hash = hashlib.sha256(normalized_for_hash.encode('utf-8', errors='ignore')).hexdigest()
    simhash = compute_simhash(normalized_for_hash)

    return {
        'page_title': title,
        'meta_description': meta_description,
        'headings': headings,
        'extracted_text': main_text,
        'paragraphs': paragraphs[:300],
        'word_count': len(main_text.split()),
        'content_hash': content_hash,
        'simhash': simhash,
        'internal_links_count': internal_links,
        'external_links_count': external_links,
        'images_total': images_total,
        'images_missing_alt': images_missing_alt,
        'canonical_url': canonical_url,
        'robots_meta': robots_meta,
        'structured_data': sorted(set(structured_data)),
        'published_at': published_at,
        'modified_at': modified_at,
        'has_author_or_org': bool(
            soup.find(attrs={'rel': 'author'})
            or any(s in structured_data for s in ('Organization', 'Person', 'Article', 'BlogPosting'))
        ),
    }


def extract_page_for_analysis(
    analysis: ContentAnalysis,
    tracked_path: TrackedPath,
    robot_parser: RobotFileParser | None = None,
) -> ExtractedPageContent:
    """Fetch and extract main content for a TrackedPath respecting robots.txt and SSRF rules."""
    url = tracked_path.normalized_url

    if robot_parser and not getattr(robot_parser, 'allow_all', False):
        if not robot_parser.can_fetch('WebTraceBot', url):
            return ExtractedPageContent.objects.create(
                tracked_path=tracked_path,
                content_analysis=analysis,
                extraction_status='blocked',
                extraction_error='Disallowed by robots.txt.',
            )

    try:
        resp = safe_http_get(url, timeout=10, max_bytes=2 * 1024 * 1024)
        if resp.status_code in (401, 403):
            return ExtractedPageContent.objects.create(
                tracked_path=tracked_path,
                content_analysis=analysis,
                extraction_status='blocked',
                extraction_error=f'HTTP {resp.status_code} access restricted.',
            )
        if resp.status_code >= 400:
            return ExtractedPageContent.objects.create(
                tracked_path=tracked_path,
                content_analysis=analysis,
                extraction_status='failed',
                extraction_error=f'HTTP {resp.status_code} response.',
            )

        html = resp.text
        parsed = extract_main_content_from_html(html, resp.url)
        if _needs_js_rendering(html, parsed['extracted_text']):
            try:
                rendered_html = _fetch_rendered_html_playwright(resp.url)
                parsed = extract_main_content_from_html(rendered_html, resp.url)
            except Exception:
                pass

        if parsed['page_title'] and not tracked_path.page_title:
            tracked_path.page_title = parsed['page_title'][:500]
            tracked_path.save(update_fields=['page_title'])

        return ExtractedPageContent.objects.create(
            tracked_path=tracked_path,
            content_analysis=analysis,
            page_title=parsed['page_title'],
            meta_description=parsed['meta_description'],
            headings=parsed['headings'],
            extracted_text=parsed['extracted_text'],
            paragraphs=parsed['paragraphs'],
            word_count=parsed['word_count'],
            content_hash=parsed['content_hash'],
            simhash=parsed['simhash'],
            internal_links_count=parsed['internal_links_count'],
            external_links_count=parsed['external_links_count'],
            images_total=parsed['images_total'],
            images_missing_alt=parsed['images_missing_alt'],
            canonical_url=parsed['canonical_url'],
            robots_meta=parsed['robots_meta'],
            structured_data=parsed['structured_data'],
            published_at=parsed['published_at'],
            modified_at=parsed['modified_at'],
            extraction_status='success' if parsed['word_count'] > 0 else 'partial',
        )
    except Exception as exc:
        return ExtractedPageContent.objects.create(
            tracked_path=tracked_path,
            content_analysis=analysis,
            extraction_status='failed',
            extraction_error=str(exc)[:250],
        )
