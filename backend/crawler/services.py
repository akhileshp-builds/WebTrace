import re
import uuid
from collections import Counter, deque
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
from django.core.files.base import ContentFile
from django.utils import timezone

from security.url_security_service import URLSecurityError, normalize_user_url, safe_http_get, validate_url_safety
from websites.models import TrackedPath, Website
from .models import CrawlJob, MobileCheckReport


def run_internal_crawl(website: Website, max_pages: int = 15) -> CrawlJob:
    """
    Crawl internal links of a Website respecting robots.txt and SSRF rules,
    detecting status codes, duplicate titles/descriptions, missing H1/alt, and depth.
    """
    max_pages = max(1, min(int(max_pages), 30))
    job = CrawlJob.objects.create(website=website, status='running', max_pages=max_pages)

    start_url = website.original_url
    parsed_root = urlparse(start_url)
    origin = f'{parsed_root.scheme}://{parsed_root.netloc}'

    rp = RobotFileParser()
    try:
        robots_resp = safe_http_get(f'{origin}/robots.txt', timeout=5, max_bytes=128 * 1024)
        if robots_resp.status_code == 200:
            rp.parse(robots_resp.text.splitlines())
        else:
            rp.allow_all = True
    except Exception:
        rp.allow_all = True

    visited = set()
    queue = deque([(start_url, 0)])
    crawled_pages: List[Dict[str, Any]] = []
    broken_links: List[Dict[str, Any]] = []
    total_internal = 0
    total_external = 0

    while queue and len(crawled_pages) < max_pages:
        current_url, depth = queue.popleft()
        if current_url in visited:
            continue
        visited.add(current_url)

        if not getattr(rp, 'allow_all', False) and not rp.can_fetch('WebTraceBot', current_url):
            continue

        try:
            resp = safe_http_get(current_url, timeout=8, max_bytes=1024 * 1024)
        except Exception:
            broken_links.append({'url': current_url, 'status': 'Unreachable'})
            continue

        status_code = resp.status_code
        if status_code >= 400:
            broken_links.append({'url': current_url, 'status': status_code})

        ctype = (resp.headers.get('Content-Type') or '').lower()
        if 'text/html' not in ctype:
            continue

        soup = BeautifulSoup(resp.text[:300000], 'lxml')
        title = (soup.title.string or '').strip()[:250] if soup.title and soup.title.string else ''
        desc_tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
        meta_desc = (desc_tag.get('content') or '').strip()[:300] if desc_tag else ''
        canon_tag = soup.find('link', attrs={'rel': 'canonical'})
        canonical = (canon_tag.get('href') or '').strip()[:400] if canon_tag else ''
        h1_count = len(soup.find_all('h1'))
        imgs = soup.find_all('img')
        missing_alt = sum(1 for im in imgs if not (im.get('alt') or '').strip())

        page_internal = 0
        page_external = 0
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if not href or href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                continue
            abs_url = urljoin(resp.url, href).split('#')[0]
            try:
                norm = normalize_user_url(abs_url, resolve_dns=False)
            except URLSecurityError:
                continue

            if norm.normalized_domain == website.normalized_domain:
                page_internal += 1
                total_internal += 1
                lower_p = norm.path.lower()
                if not any(lower_p.endswith(ext) for ext in ('.jpg', '.png', '.gif', '.svg', '.pdf', '.css', '.js', '.zip')):
                    if norm.normalized_url not in visited and len(visited) + len(queue) < max_pages * 3:
                        queue.append((norm.normalized_url, depth + 1))
                    TrackedPath.objects.get_or_create(
                        website=website,
                        path=norm.path[:1500],
                        defaults={
                            'normalized_url': norm.normalized_url[:2048],
                            'discovery_source': 'playwright',
                            'is_homepage': norm.is_homepage,
                        },
                    )
            else:
                page_external += 1
                total_external += 1

        path_str = urlparse(resp.url).path or '/'
        crawled_pages.append({
            'url': resp.url,
            'path': path_str,
            'status_code': status_code,
            'title': title,
            'meta_description': meta_desc,
            'canonical': canonical,
            'h1_count': h1_count,
            'images_missing_alt': missing_alt,
            'internal_links': page_internal,
            'external_links': page_external,
            'depth': depth,
        })

    title_counts = Counter(p['title'] for p in crawled_pages if p['title'])
    desc_counts = Counter(p['meta_description'] for p in crawled_pages if p['meta_description'])

    job.status = 'completed'
    job.pages_crawled = len(crawled_pages)
    job.results = crawled_pages
    job.summary = {
        'pages_crawled': len(crawled_pages),
        'total_internal_links': total_internal,
        'total_external_links': total_external,
        'broken_links': broken_links[:25],
        'duplicate_titles': [t for t, c in title_counts.items() if c > 1],
        'duplicate_descriptions': [d for d, c in desc_counts.items() if c > 1],
        'missing_h1_pages': [p['path'] for p in crawled_pages if p['h1_count'] == 0],
        'missing_alt_pages': [p['path'] for p in crawled_pages if p['images_missing_alt'] > 0],
    }
    job.completed_at = timezone.now()
    job.save()
    return job


def analyze_mobile_responsiveness(website: Website, url: str) -> MobileCheckReport:
    """Capture Desktop (1440x900) and Mobile (390x844) views via Playwright and check overflow/font/touch metrics."""
    validated = validate_url_safety(url, resolve_dns=True)
    desktop_bytes = None
    mobile_bytes = None
    metrics: Dict[str, Any] = {'available': False}

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])

        def _guard(route):
            req_url = route.request.url
            if req_url.startswith(('http://', 'https://')):
                try:
                    validate_url_safety(req_url, resolve_dns=False)
                except URLSecurityError:
                    route.abort()
                    return
            route.continue_()

        # Desktop context
        d_ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        d_page = d_ctx.new_page()
        d_page.route('**/*', _guard)
        d_page.goto(validated, wait_until='domcontentloaded', timeout=20000)
        desktop_bytes = d_page.screenshot(full_page=False, type='png')
        d_ctx.close()

        # Mobile context
        m_ctx = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        m_page = m_ctx.new_page()
        m_page.route('**/*', _guard)
        m_page.goto(validated, wait_until='domcontentloaded', timeout=20000)
        mobile_bytes = m_page.screenshot(full_page=False, type='png')

        metrics = m_page.evaluate(
            """() => {
                const vp = document.querySelector('meta[name="viewport"]');
                const overflow = document.documentElement.scrollWidth > document.documentElement.clientWidth;
                const bodyFontSize = parseFloat(getComputedStyle(document.body).fontSize || '16');
                const buttons = Array.from(document.querySelectorAll('a, button'));
                const smallTargets = buttons.filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && r.height > 0 && (r.width < 32 || r.height < 32);
                }).length;
                return {
                    available: true,
                    has_viewport_meta: Boolean(vp && vp.getAttribute('content')),
                    viewport_content: vp ? vp.getAttribute('content') : '',
                    horizontal_overflow: overflow,
                    scroll_width: document.documentElement.scrollWidth,
                    client_width: document.documentElement.clientWidth,
                    body_font_size_px: bodyFontSize,
                    small_touch_targets: smallTargets,
                    total_interactive_elements: buttons.length,
                };
            }"""
        )
        m_ctx.close()
        browser.close()

    report = MobileCheckReport(website=website, url=validated, metrics=metrics)
    uid = uuid.uuid4().hex[:8]
    if desktop_bytes:
        report.desktop_screenshot.save(f'desktop_{uid}.png', ContentFile(desktop_bytes), save=False)
    if mobile_bytes:
        report.mobile_screenshot.save(f'mobile_{uid}.png', ContentFile(mobile_bytes), save=False)
    report.save()
    return report
