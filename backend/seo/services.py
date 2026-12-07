import json
import re
from typing import Any, Dict, List
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from security.url_security_service import safe_http_get
from websites.models import TrackedPath, Website
from .models import SEOReport

KNOWN_SCHEMAS = {
    'Organization',
    'LocalBusiness',
    'Product',
    'Article',
    'NewsArticle',
    'BlogPosting',
    'BreadcrumbList',
    'FAQPage',
    'WebSite',
    'WebPage',
    'Person',
    'Event',
}

AI_CRAWLERS = ('GPTBot', 'OAI-SearchBot', 'ClaudeBot', 'Google-Extended', 'PerplexityBot', 'CCBot')


def _extract_json_ld(soup: BeautifulSoup) -> Dict[str, Any]:
    schemas: List[str] = []
    valid_blocks = 0
    invalid_blocks = 0

    for script in soup.find_all('script', attrs={'type': re.compile(r'application/ld\+json', re.I)}):
        raw = (script.string or script.get_text() or '').strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            valid_blocks += 1
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict):
                    t = item.get('@type')
                    if isinstance(t, list):
                        schemas.extend(str(x) for x in t)
                    elif t:
                        schemas.append(str(t))
                    for g in item.get('@graph', []) if isinstance(item.get('@graph'), list) else []:
                        if isinstance(g, dict) and g.get('@type'):
                            schemas.append(str(g['@type']))
        except Exception:
            invalid_blocks += 1

    unique_types = sorted(set(schemas))
    return {
        'detected_types': unique_types,
        'recognized_types': [s for s in unique_types if s in KNOWN_SCHEMAS],
        'valid_blocks': valid_blocks,
        'invalid_blocks': invalid_blocks,
    }


def _check_auxiliary_file(url: str) -> Dict[str, Any]:
    try:
        resp = safe_http_get(url, timeout=6, max_bytes=256 * 1024)
        return {'accessible': resp.status_code == 200, 'status_code': resp.status_code, 'content': resp.text[:15000]}
    except Exception:
        return {'accessible': False, 'status_code': None, 'content': ''}


def analyze_seo_and_geo(website: Website, tracked_path: TrackedPath | None, url: str) -> SEOReport:
    """Analyze On-Page SEO, Technical SEO, Structured Data, and GEO/AEO AI Search Readiness."""
    resp = safe_http_get(url, timeout=14)
    html = resp.text
    soup = BeautifulSoup(html, 'lxml')
    parsed = urlparse(resp.url)
    origin = f'{parsed.scheme}://{parsed.netloc}'

    # On-Page SEO
    title = (soup.title.string or '').strip() if soup.title and soup.title.string else ''
    title_len = len(title)

    meta_desc_tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
    meta_desc = (meta_desc_tag.get('content') or '').strip() if meta_desc_tag else ''
    meta_desc_len = len(meta_desc)

    h1_list = [' '.join(h.get_text(' ', strip=True).split()) for h in soup.find_all('h1')]
    h2_list = [' '.join(h.get_text(' ', strip=True).split()) for h in soup.find_all('h2')]

    canon_tag = soup.find('link', attrs={'rel': 'canonical'})
    canonical = (canon_tag.get('href') or '').strip() if canon_tag else ''

    robots_meta_tag = soup.find('meta', attrs={'name': re.compile(r'^robots$', re.I)})
    robots_meta = (robots_meta_tag.get('content') or '').strip() if robots_meta_tag else ''
    has_noindex = 'noindex' in robots_meta.lower()

    viewport_tag = soup.find('meta', attrs={'name': re.compile(r'^viewport$', re.I)})
    has_viewport = bool(viewport_tag and viewport_tag.get('content'))

    html_tag = soup.find('html')
    lang_attr = (html_tag.get('lang') or '').strip() if html_tag else ''

    imgs = soup.find_all('img')
    imgs_missing_alt = sum(1 for im in imgs if not (im.get('alt') or '').strip())

    internal_links = 0
    external_links = 0
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
            continue
        link_host = (urlparse(href).hostname or '').lower()
        if not link_host or link_host == parsed.hostname:
            internal_links += 1
        else:
            external_links += 1

    og_tags = {
        m.get('property'): m.get('content', '')
        for m in soup.find_all('meta', attrs={'property': re.compile(r'^og:', re.I)})
        if m.get('property')
    }
    twitter_tags = {
        m.get('name'): m.get('content', '')
        for m in soup.find_all('meta', attrs={'name': re.compile(r'^twitter:', re.I)})
        if m.get('name')
    }
    hreflang_count = len(soup.find_all('link', attrs={'rel': 'alternate', 'hreflang': True}))

    # Technical files
    robots_file = _check_auxiliary_file(f'{origin}/robots.txt')
    sitemap_file = _check_auxiliary_file(f'{origin}/sitemap.xml')
    llms_file = _check_auxiliary_file(f'{origin}/llms.txt')

    structured = _extract_json_ld(soup)

    # Audit checks list
    checks: List[Dict[str, Any]] = []
    recommendations: List[Dict[str, str]] = []

    def _add_check(key: str, label: str, passed: bool, severity: str, detail: str, rec: str = ''):
        checks.append({'key': key, 'label': label, 'status': 'passed' if passed else severity, 'detail': detail})
        if not passed and rec:
            recommendations.append({'priority': 'high' if severity == 'failed' else 'medium', 'title': label, 'recommendation': rec})

    _add_check('https', 'HTTPS Protocol', parsed.scheme == 'https', 'failed', f'Final scheme: {parsed.scheme}', 'Serve all pages over HTTPS.')
    _add_check('title', 'Title Tag Present (10–65 chars)', 10 <= title_len <= 65, 'warning' if title_len > 0 else 'failed', f'{title_len} characters', 'Write a concise, descriptive <title> between 10 and 65 characters.')
    _add_check('meta_desc', 'Meta Description (50–160 chars)', 50 <= meta_desc_len <= 160, 'warning' if meta_desc_len > 0 else 'failed', f'{meta_desc_len} characters', 'Add a compelling meta description (50–160 characters).')
    _add_check('h1', 'Single Primary H1 Heading', len(h1_list) == 1, 'warning', f'Found {len(h1_list)} H1 tag(s)', 'Use a single clear <h1> heading per page.')
    _add_check('canonical', 'Canonical Tag Present', bool(canonical), 'warning', canonical or 'Missing', 'Specify a <link rel="canonical"> URL.')
    _add_check('indexable', 'No Accidental Noindex Directive', not has_noindex, 'failed', robots_meta or 'Indexable', 'Remove noindex if this page should appear in search engines.')
    _add_check('viewport', 'Mobile Viewport Meta Tag', has_viewport, 'failed', 'Present' if has_viewport else 'Missing', 'Include <meta name="viewport" content="width=device-width, initial-scale=1">.')
    _add_check('lang', 'HTML Lang Attribute', bool(lang_attr), 'warning', lang_attr or 'Missing', 'Set <html lang="..."> for language clarity.')
    _add_check('img_alt', 'Image Alt Attributes', imgs_missing_alt == 0, 'warning', f'{imgs_missing_alt} of {len(imgs)} images missing alt', 'Add descriptive alt attributes to all informative images.')
    _add_check('robots_txt', 'robots.txt Accessible', robots_file['accessible'], 'warning', f"HTTP {robots_file['status_code']}" if robots_file['status_code'] else 'Unreachable', 'Publish a valid /robots.txt file.')
    _add_check('sitemap_xml', 'sitemap.xml Accessible', sitemap_file['accessible'], 'warning', f"HTTP {sitemap_file['status_code']}" if sitemap_file['status_code'] else 'Unreachable', 'Publish an XML sitemap at /sitemap.xml.')
    _add_check('structured_data', 'JSON-LD Structured Data', structured['valid_blocks'] > 0, 'warning', f"{len(structured['detected_types'])} schema types", 'Add JSON-LD schema markup (Organization, WebSite, FAQPage, Product, or Article).')
    _add_check('og_tags', 'Open Graph Metadata', bool(og_tags), 'warning', f'{len(og_tags)} OG tags', 'Add og:title, og:description, and og:image tags.')

    passed_n = sum(1 for c in checks if c['status'] == 'passed')
    seo_score = round((passed_n / len(checks)) * 100) if checks else None

    # GEO / AEO / AI Search Readiness
    robots_txt_lower = robots_file['content'].lower()
    crawler_policies = {}
    for bot in AI_CRAWLERS:
        bot_l = bot.lower()
        if f'user-agent: {bot_l}' in robots_txt_lower:
            crawler_policies[bot] = 'explicit_rule_found'
        else:
            crawler_policies[bot] = 'default_allowed_or_unspecified'

    has_semantic = bool(soup.find('main') and (soup.find('article') or soup.find('section')))
    has_faq_or_qa = 'FAQPage' in structured['detected_types'] or any('?' in h for h in h2_list)
    has_org_or_author = any(s in structured['detected_types'] for s in ('Organization', 'Person', 'Article', 'NewsArticle'))

    clarity_score = min(100, (35 if title else 0) + (25 if len(h1_list) == 1 else 10) + (20 if len(h2_list) >= 2 else 0) + (20 if has_semantic else 0))
    schema_score = min(100, (50 if structured['valid_blocks'] > 0 else 0) + min(50, len(structured['detected_types']) * 20))
    answer_score = min(100, (30 if meta_desc else 0) + (30 if has_faq_or_qa else 0) + (20 if llms_file['accessible'] else 0) + (20 if has_org_or_author else 0))
    geo_aeo_score = round((clarity_score + schema_score + answer_score) / 3)

    geo_aeo_results = {
        'content_clarity_score': clarity_score,
        'structured_data_score': schema_score,
        'answer_readiness_score': answer_score,
        'llms_txt_present': llms_file['accessible'],
        'entity_info_present': has_org_or_author,
        'faq_signals_present': has_faq_or_qa,
        'semantic_html_present': has_semantic,
        'ai_crawler_policies': crawler_policies,
        'disclaimer': 'Technical AI-readiness signals only; does not measure live visibility inside ChatGPT, Gemini, or Perplexity.',
    }

    return SEOReport.objects.create(
        website=website,
        tracked_path=tracked_path,
        url=resp.url,
        overall_score=seo_score,
        geo_aeo_score=geo_aeo_score,
        audit_results={
            'title': title,
            'title_length': title_len,
            'meta_description': meta_desc,
            'meta_description_length': meta_desc_len,
            'h1_count': len(h1_list),
            'h1_samples': h1_list[:5],
            'h2_count': len(h2_list),
            'canonical': canonical,
            'robots_meta': robots_meta,
            'lang': lang_attr,
            'internal_links': internal_links,
            'external_links': external_links,
            'images_total': len(imgs),
            'images_missing_alt': imgs_missing_alt,
            'og_tags': og_tags,
            'twitter_tags': twitter_tags,
            'hreflang_count': hreflang_count,
            'checks': checks,
            'passed_count': passed_n,
            'failed_count': sum(1 for c in checks if c['status'] == 'failed'),
            'warning_count': sum(1 for c in checks if c['status'] == 'warning'),
        },
        structured_data=structured,
        geo_aeo_results=geo_aeo_results,
        recommendations=recommendations,
    )
