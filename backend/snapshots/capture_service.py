import hashlib
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone as dj_timezone

from security.url_security_service import URLSecurityError, safe_http_get, validate_url_safety
from websites.models import TrackedPath, Website
from .models import Snapshot


CAPTCHA_MARKERS = (
    'cf-turnstile',
    'g-recaptcha',
    'h-captcha',
    'verify you are human',
    'captcha-delivery',
    'are you a robot',
)


def extract_html_intelligence(html: str, base_url: str) -> Tuple[str, Dict[str, Any]]:
    """Extract normalized visible text and structured DOM/metadata from HTML."""
    soup = BeautifulSoup(html or '', 'lxml')

    title = ''
    if soup.title and soup.title.string:
        title = soup.title.string.strip()[:500]

    meta_desc = ''
    desc_tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
    if desc_tag and desc_tag.get('content'):
        meta_desc = desc_tag['content'].strip()[:1000]

    og_title = ''
    og_tag = soup.find('meta', attrs={'property': 'og:title'})
    if og_tag and og_tag.get('content'):
        og_title = og_tag['content'].strip()[:500]

    canonical = ''
    canon_tag = soup.find('link', attrs={'rel': 'canonical'})
    if canon_tag and canon_tag.get('href'):
        canonical = canon_tag['href'].strip()[:2048]

    headings: List[Dict[str, str]] = []
    for tag_name in ('h1', 'h2', 'h3'):
        for h in soup.find_all(tag_name):
            txt = ' '.join(h.get_text(' ', strip=True).split())
            if txt:
                headings.append({'level': tag_name, 'text': txt[:300]})
            if len(headings) >= 50:
                break

    links: List[Dict[str, str]] = []
    seen_hrefs = set()
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if not href or href.startswith('#') or href.startswith('javascript:'):
            continue
        if href not in seen_hrefs:
            seen_hrefs.add(href)
            links.append({
                'href': href[:500],
                'text': ' '.join(a.get_text(' ', strip=True).split())[:120],
            })
        if len(links) >= 80:
            break

    nav_links: List[str] = []
    for nav in soup.find_all('nav'):
        for a in nav.find_all('a', href=True):
            txt = ' '.join(a.get_text(' ', strip=True).split())
            if txt:
                nav_links.append(txt[:80])
            if len(nav_links) >= 30:
                break

    images: List[Dict[str, str]] = []
    for img in soup.find_all('img'):
        src = (img.get('src') or img.get('data-src') or '').strip()
        if src:
            images.append({
                'src': src[:500],
                'alt': (img.get('alt') or '').strip()[:200],
            })
        if len(images) >= 40:
            break

    dom_summary = {
        'has_header': bool(soup.find('header')),
        'has_nav': bool(soup.find('nav')),
        'has_main': bool(soup.find('main')),
        'has_footer': bool(soup.find('footer')),
        'section_count': len(soup.find_all('section')),
        'form_count': len(soup.find_all('form')),
        'button_count': len(soup.find_all('button')),
        'total_links': len(soup.find_all('a')),
        'total_images': len(soup.find_all('img')),
        'script_count': len(soup.find_all('script')),
    }

    for tag in soup(['script', 'style', 'noscript', 'svg']):
        tag.decompose()
    raw_text = soup.get_text('\n', strip=True)
    lines = [' '.join(line.split()) for line in raw_text.splitlines()]
    normalized_text = '\n'.join(line for line in lines if line)[:150000]

    metadata = {
        'title': title,
        'meta_description': meta_desc,
        'og_title': og_title,
        'canonical': canonical,
        'headings': headings,
        'nav_links': nav_links,
        'links': links,
        'images': images,
        'dom_summary': dom_summary,
        'word_count': len(normalized_text.split()),
        'base_url': base_url,
    }
    return normalized_text, metadata


def _detect_protection_wall(html: str, status_code: Optional[int]) -> Optional[str]:
    lower = (html or '').lower()
    if status_code == 401:
        return 'Authentication required (HTTP 401). WebTrace does not bypass login gates.'
    if any(marker in lower for marker in CAPTCHA_MARKERS):
        return 'CAPTCHA or anti-bot verification detected. WebTrace does not bypass CAPTCHA challenges.'
    if status_code == 403 and ('cloudflare' in lower or 'access denied' in lower):
        return 'Access restricted by target website (HTTP 403).'
    return None


def check_live_url_metadata(url: str) -> Dict[str, Any]:
    """Safely check live availability, status code, title, and favicon without Playwright."""
    try:
        resp = safe_http_get(url, timeout=8, max_bytes=1024 * 1024)
        html = resp.text[:300000]
        _, meta = extract_html_intelligence(html, resp.url)
        parsed = urlparse(resp.url)
        favicon = f'{parsed.scheme}://{parsed.netloc}/favicon.ico'
        return {
            'reachable': True,
            'status_code': resp.status_code,
            'final_url': resp.url,
            'title': meta.get('title', ''),
            'meta_description': meta.get('meta_description', ''),
            'favicon_url': favicon,
            'checked_at': dj_timezone.now().isoformat(),
        }
    except Exception as exc:
        return {
            'reachable': False,
            'status_code': None,
            'error': str(exc)[:200],
            'checked_at': dj_timezone.now().isoformat(),
        }


def capture_page_snapshot(
    website: Website,
    tracked_path: TrackedPath,
    user=None,
    snapshot_type: str = 'webtrace_capture',
) -> Snapshot:
    """
    Execute an SSRF-safe capture of a tracked_path using Playwright (with HTTP fallback),
    storing screenshot, HTML, extracted text, and metadata in media storage + PostgreSQL.
    """
    target_url = tracked_path.normalized_url
    try:
        validated_url = validate_url_safety(target_url, resolve_dns=True)
    except URLSecurityError as exc:
        now = dj_timezone.now()
        return Snapshot.objects.create(
            website=website,
            tracked_path=tracked_path,
            provider='webtrace',
            snapshot_type=snapshot_type,
            original_url=target_url,
            normalized_url=target_url,
            captured_at=now,
            capture_date=now.date(),
            timestamp=now.strftime('%Y%m%d%H%M%S'),
            availability_status='unavailable',
            capture_status='blocked',
            failure_reason=str(exc),
            created_by=user,
        )

    previous_snap = (
        Snapshot.objects.filter(
            tracked_path=tracked_path,
            provider='webtrace',
            capture_status__in=('success', 'partial'),
        )
        .order_by('-captured_at')
        .first()
    )

    screenshot_bytes: Optional[bytes] = None
    html_content = ''
    status_code: Optional[int] = None
    capture_status = 'success'
    failure_reason = ''

    # Attempt Playwright capture first
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
            context = browser.new_context(
                viewport={'width': 1440, 'height': 900},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) WebTraceBot/1.0',
            )
            page = context.new_page()

            def _route_guard(route):
                req_url = route.request.url
                if req_url.startswith(('http://', 'https://')):
                    try:
                        validate_url_safety(req_url, resolve_dns=False)
                    except URLSecurityError:
                        route.abort()
                        return
                route.continue_()

            page.route('**/*', _route_guard)
            timeout_ms = getattr(settings, 'PLAYWRIGHT_TIMEOUT_MS', 25000)
            response = page.goto(validated_url, wait_until='domcontentloaded', timeout=timeout_ms)
            if response:
                status_code = response.status
            try:
                page.wait_for_load_state('networkidle', timeout=6000)
            except Exception:
                pass

            html_content = page.content()
            screenshot_bytes = page.screenshot(full_page=True, type='png')
            context.close()
            browser.close()
    except Exception as pw_exc:
        # Fallback to SSRF-safe HTTP GET if Playwright fails or isn't installed
        try:
            resp = safe_http_get(validated_url, timeout=15)
            status_code = resp.status_code
            html_content = resp.text
            capture_status = 'partial'
            failure_reason = f'Screenshot unavailable (headless browser fallback): {str(pw_exc)[:180]}'
        except Exception as http_exc:
            now = dj_timezone.now()
            return Snapshot.objects.create(
                website=website,
                tracked_path=tracked_path,
                provider='webtrace',
                snapshot_type=snapshot_type,
                original_url=target_url,
                normalized_url=validated_url,
                captured_at=now,
                capture_date=now.date(),
                timestamp=now.strftime('%Y%m%d%H%M%S'),
                status_code=status_code,
                availability_status='unavailable',
                capture_status='failed',
                failure_reason=f'Capture failed: {str(http_exc)[:220]}',
                previous_snapshot=previous_snap,
                created_by=user,
            )

    protection_note = _detect_protection_wall(html_content, status_code)
    if protection_note:
        capture_status = 'blocked' if status_code in (401, 403) else 'partial'
        failure_reason = protection_note

    extracted_text, page_metadata = extract_html_intelligence(html_content, validated_url)
    digest = hashlib.sha256(extracted_text.encode('utf-8', errors='ignore')).hexdigest()
    now = dj_timezone.now()
    ts = now.strftime('%Y%m%d%H%M%S')

    if page_metadata.get('title') and not tracked_path.page_title:
        tracked_path.page_title = page_metadata['title'][:500]
    tracked_path.last_checked_at = now
    tracked_path.save(update_fields=['page_title', 'last_checked_at'])

    if tracked_path.is_homepage and page_metadata.get('title') and not website.title:
        website.title = page_metadata['title'][:500]
    website.live_status_code = status_code
    website.live_checked_at = now
    website.save(update_fields=['title', 'live_status_code', 'live_checked_at', 'updated_at'])

    snap = Snapshot(
        website=website,
        tracked_path=tracked_path,
        provider='webtrace',
        snapshot_type=snapshot_type,
        original_url=target_url,
        normalized_url=validated_url,
        captured_at=now,
        capture_date=now.date(),
        timestamp=ts,
        status_code=status_code,
        mime_type='text/html',
        digest=digest,
        extracted_text=extracted_text,
        page_metadata=page_metadata,
        availability_status='available' if capture_status == 'success' else 'partially_available',
        capture_status=capture_status,
        failure_reason=failure_reason,
        previous_snapshot=previous_snap,
        created_by=user,
    )

    unique_id = uuid.uuid4().hex[:10]
    if screenshot_bytes:
        snap.screenshot.save(f'snap_{ts}_{unique_id}.png', ContentFile(screenshot_bytes), save=False)
    if html_content:
        snap.html_file.save(
            f'snap_{ts}_{unique_id}.html',
            ContentFile(html_content.encode('utf-8', errors='replace')),
            save=False,
        )

    snap.save()
    return snap
