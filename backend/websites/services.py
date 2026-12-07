import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from django.utils import timezone

from archives.services.archive_service import persist_archive_snapshots, query_all_archive_providers
from archives.services.arquivo_service import discover_arquivo_urls
from archives.services.commoncrawl_service import discover_commoncrawl_urls
from archives.services.wayback_service import discover_wayback_urls
from security.url_security_service import URLSecurityError, normalize_user_url, safe_http_get
from snapshots.capture_service import check_live_url_metadata
from .models import SearchHistory, TrackedPath, Website


def _extract_path_for_domain(candidate_url: str, target_domain: str) -> str | None:
    try:
        norm = normalize_user_url(candidate_url, resolve_dns=False)
    except URLSecurityError:
        return None
    if norm.normalized_domain != target_domain:
        return None
    # Skip obvious binary/asset extensions for inner-page tree clarity
    lower_path = norm.path.lower()
    if any(lower_path.endswith(ext) for ext in ('.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.css', '.js', '.ico', '.pdf', '.woff', '.woff2')):
        return None
    return norm.path


def _discover_from_robots_and_sitemap(website: Website) -> List[Dict[str, Any]]:
    discovered: List[Dict[str, Any]] = []
    base = f'https://{website.domain}'
    sitemap_urls: List[str] = [f'{base}/sitemap.xml']

    try:
        robots_resp = safe_http_get(f'{base}/robots.txt', timeout=6, max_bytes=256 * 1024)
        if robots_resp.status_code == 200:
            for line in robots_resp.text.splitlines():
                if line.lower().startswith('sitemap:'):
                    sm_url = line.split(':', 1)[1].strip()
                    if sm_url:
                        sitemap_urls.insert(0, sm_url)
    except Exception:
        pass

    seen_sitemaps = set()
    for sm_url in sitemap_urls[:4]:
        if sm_url in seen_sitemaps:
            continue
        seen_sitemaps.add(sm_url)
        try:
            resp = safe_http_get(sm_url, timeout=8, max_bytes=1024 * 1024)
            if resp.status_code != 200:
                continue
            root = ElementTree.fromstring(resp.content)
            for elem in root.iter():
                tag = elem.tag.split('}')[-1].lower()
                if tag == 'loc' and elem.text:
                    loc = elem.text.strip()
                    if loc.endswith('.xml') and len(seen_sitemaps) < 6:
                        sitemap_urls.append(loc)
                    else:
                        discovered.append({'url': loc, 'discovery_source': 'sitemap'})
                if len(discovered) >= 120:
                    break
        except Exception:
            continue

    return discovered


def _discover_from_live_links(website: Website) -> List[Dict[str, Any]]:
    discovered: List[Dict[str, Any]] = []
    try:
        resp = safe_http_get(website.original_url, timeout=8, max_bytes=1024 * 1024)
        if resp.status_code >= 400:
            return []
        soup = BeautifulSoup(resp.text, 'lxml')
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if not href or href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                continue
            full_url = urljoin(resp.url, href)
            title = ' '.join(a.get_text(' ', strip=True).split())[:200]
            discovered.append({
                'url': full_url,
                'title': title,
                'discovery_source': 'playwright',
            })
            if len(discovered) >= 100:
                break
    except Exception:
        pass
    return discovered


def discover_inner_pages(website: Website) -> Dict[str, Any]:
    """
    Run multi-source inner-page discovery for a Website across Wayback, Arquivo.pt,
    Common Crawl, sitemap.xml/robots.txt, and live homepage links.
    """
    tasks = {
        'wayback': lambda: discover_wayback_urls(website.normalized_domain, limit=100),
        'arquivo': lambda: discover_arquivo_urls(website.normalized_domain, limit=40),
        'commoncrawl': lambda: discover_commoncrawl_urls(website.normalized_domain, limit=50),
        'sitemap': lambda: _discover_from_robots_and_sitemap(website),
        'live_links': lambda: _discover_from_live_links(website),
    }

    source_summary: Dict[str, Any] = {}
    all_candidates: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=5) as executor:
        future_map = {executor.submit(fn): name for name, fn in tasks.items()}
        for future in as_completed(future_map):
            name = future_map[future]
            try:
                items = future.result()
                all_candidates.extend(items)
                source_summary[name] = {'status': 'ok', 'discovered': len(items)}
            except Exception as exc:
                source_summary[name] = {'status': 'error', 'discovered': 0, 'error': str(exc)[:120]}

    existing_paths = set(
        TrackedPath.objects.filter(website=website).values_list('path', flat=True)
    )
    created_count = 0
    to_create = []

    for item in all_candidates:
        raw_u = item.get('url', '')
        path = _extract_path_for_domain(raw_u, website.normalized_domain)
        if not path or path in existing_paths:
            continue
        existing_paths.add(path)
        full_norm_url = f'https://{website.domain}{path}'
        to_create.append(
            TrackedPath(
                website=website,
                path=path[:1500],
                normalized_url=full_norm_url[:2048],
                page_title=(item.get('title') or '')[:500],
                discovery_source=item.get('discovery_source', 'wayback'),
                is_homepage=(path == '/'),
            )
        )
        if len(to_create) >= 200:
            break

    if to_create:
        TrackedPath.objects.bulk_create(to_create, ignore_conflicts=True)
        created_count = len(to_create)

    return {
        'created_count': created_count,
        'source_summary': source_summary,
    }


def search_and_sync_website(raw_url: str, user=None) -> Dict[str, Any]:
    """
    Validate and normalize a URL, create/update Website & TrackedPath records,
    query live metadata and multi-source archive providers, and persist results.
    """
    norm = normalize_user_url(raw_url, resolve_dns=True)

    website, created = Website.objects.get_or_create(
        normalized_domain=norm.normalized_domain,
        defaults={
            'owner': user if (user and user.is_authenticated) else None,
            'domain': norm.domain,
            'original_url': f'{norm.scheme}://{norm.domain}/',
            'favicon_url': f'{norm.scheme}://{norm.domain}/favicon.ico',
        },
    )

    # Always ensure homepage TrackedPath exists
    homepage_path, _ = TrackedPath.objects.get_or_create(
        website=website,
        path='/',
        defaults={
            'normalized_url': f'{norm.scheme}://{norm.domain}/',
            'discovery_source': 'user_search',
            'is_homepage': True,
        },
    )

    if norm.is_homepage:
        target_path = homepage_path
    else:
        target_path, _ = TrackedPath.objects.get_or_create(
            website=website,
            path=norm.path[:1500],
            defaults={
                'normalized_url': norm.normalized_url[:2048],
                'discovery_source': 'user_search',
                'is_homepage': False,
            },
        )

    SearchHistory.objects.create(
        user=user if (user and user.is_authenticated) else None,
        query=norm.original_url[:2048],
        normalized_url=norm.normalized_url[:2048],
        website=website,
        tracked_path=target_path,
    )

    from snapshots.models import Snapshot

    has_cached_archives = Snapshot.objects.filter(
        tracked_path=target_path, snapshot_type='historical_archive'
    ).exists()

    # Run live metadata check (and multi-archive query if not yet cached) in parallel
    with ThreadPoolExecutor(max_workers=2) as executor:
        live_future = executor.submit(check_live_url_metadata, target_path.normalized_url)
        archive_future = (
            None
            if has_cached_archives
            else executor.submit(query_all_archive_providers, target_path.normalized_url)
        )
        live_info = live_future.result()
        if archive_future is not None:
            archive_info = archive_future.result()
        else:
            archive_info = {
                'snapshots': [],
                'provider_statuses': {
                    'cache': {
                        'provider': 'wayback',
                        'status': 'ok',
                        'count': Snapshot.objects.filter(tracked_path=target_path, snapshot_type='historical_archive').count(),
                        'message': 'Loaded cached archive records.',
                    }
                },
                'external_links': [],
            }

    if live_info.get('reachable'):
        website.live_status_code = live_info.get('status_code')
        website.live_checked_at = timezone.now()
        if live_info.get('title'):
            if target_path.is_homepage and not website.title:
                website.title = live_info['title'][:500]
            if not target_path.page_title:
                target_path.page_title = live_info['title'][:500]
                target_path.save(update_fields=['page_title'])
        if live_info.get('favicon_url') and not website.favicon_url:
            website.favicon_url = live_info['favicon_url'][:2048]
        website.save(update_fields=['title', 'favicon_url', 'live_status_code', 'live_checked_at', 'updated_at'])

    persist_archive_snapshots(website, target_path, archive_info['snapshots'])

    return {
        'website': website,
        'selected_path': target_path,
        'is_homepage_search': norm.is_homepage,
        'live_info': live_info,
        'provider_statuses': archive_info['provider_statuses'],
        'external_links': archive_info['external_links'],
    }


def resolve_target_website_and_path(website_id=None, page_id=None, raw_url=''):
    """
    Shared helper to resolve (Website, TrackedPath, normalized_url) from any combination
    of website_id, page_id, or raw_url with SSRF validation.
    """
    website = Website.objects.filter(pk=website_id).first() if website_id else None
    tracked_path = TrackedPath.objects.select_related('website').filter(pk=page_id).first() if page_id else None

    if tracked_path and not website:
        website = tracked_path.website
    if not raw_url and tracked_path:
        raw_url = tracked_path.normalized_url
    elif not raw_url and website:
        raw_url = website.original_url

    norm = normalize_user_url(raw_url, resolve_dns=True)

    if not website:
        website, _ = Website.objects.get_or_create(
            normalized_domain=norm.normalized_domain,
            defaults={
                'domain': norm.domain,
                'original_url': f'{norm.scheme}://{norm.domain}/',
                'favicon_url': f'{norm.scheme}://{norm.domain}/favicon.ico',
            },
        )
    if not tracked_path:
        tracked_path, _ = TrackedPath.objects.get_or_create(
            website=website,
            path=norm.path[:1500],
            defaults={
                'normalized_url': norm.normalized_url[:2048],
                'is_homepage': norm.is_homepage,
            },
        )

    return website, tracked_path, norm.normalized_url
