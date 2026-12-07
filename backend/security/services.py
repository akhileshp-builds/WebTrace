from typing import Any, Dict, List
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from security.url_security_service import safe_http_get
from technology.services import _fetch_tls_info, _query_dns_google
from websites.models import Website
from .models import SecurityReport


SECURITY_HEADERS_SPEC = [
    ('strict-transport-security', 'Strict-Transport-Security', 'Enforces HTTPS connections (HSTS).'),
    ('content-security-policy', 'Content-Security-Policy', 'Restricts script/style/frame origins to mitigate XSS.'),
    ('x-content-type-options', 'X-Content-Type-Options', 'Prevents MIME-type sniffing (nosniff).'),
    ('x-frame-options', 'X-Frame-Options', 'Protects against clickjacking in legacy browsers.'),
    ('referrer-policy', 'Referrer-Policy', 'Controls referrer information sent on navigation.'),
    ('permissions-policy', 'Permissions-Policy', 'Restricts browser APIs (camera, geolocation, mic).'),
]


def analyze_website_security(website: Website, url: str) -> SecurityReport:
    """Analyze publicly observable HTTP security headers, TLS, cookies, mixed content, and email DNS."""
    resp = safe_http_get(url, timeout=14)
    lower_headers = {k.lower(): v for k, v in resp.headers.items()}
    parsed = urlparse(resp.url)

    headers_report: Dict[str, Any] = {}
    present_count = 0
    missing_items: List[Dict[str, str]] = []

    for key, label, desc in SECURITY_HEADERS_SPEC:
        val = lower_headers.get(key)
        present = bool(val)
        if present:
            present_count += 1
        else:
            missing_items.append({
                'header': label,
                'remediation': f'Configure {label} on your web server or CDN. {desc}',
            })
        headers_report[label] = {
            'present': present,
            'value': val or '',
            'description': desc,
        }

    # Mixed content check on HTTPS pages
    mixed_content = []
    if parsed.scheme == 'https':
        soup = BeautifulSoup(resp.text[:300000], 'lxml')
        for tag, attr in (('script', 'src'), ('img', 'src'), ('link', 'href'), ('iframe', 'src')):
            for el in soup.find_all(tag):
                ref = (el.get(attr) or '').strip()
                if ref.lower().startswith('http://'):
                    mixed_content.append({'tag': tag, 'url': ref[:200]})
                    if len(mixed_content) >= 15:
                        break

    # Cookie flags
    cookie_audit = []
    for cookie in resp.cookies:
        rest = {str(k).lower(): v for k, v in (cookie._rest or {}).items()}
        cookie_audit.append({
            'name': cookie.name,
            'secure': bool(cookie.secure),
            'http_only': 'httponly' in rest,
            'same_site': rest.get('samesite', 'Not set'),
        })

    # HTTP -> HTTPS redirect check
    http_redirects_to_https = False
    try:
        http_resp = requests.get(f'http://{website.domain}/', timeout=6, allow_redirects=False)
        loc = (http_resp.headers.get('Location') or '').lower()
        http_redirects_to_https = http_resp.status_code in (301, 302, 307, 308) and loc.startswith('https://')
    except Exception:
        pass

    # TLS & Email DNS
    tls_data = _fetch_tls_info(parsed.hostname or website.domain) if parsed.scheme == 'https' else {'valid': False}
    txt_records = _query_dns_google(website.normalized_domain, 'TXT')
    dmarc_records = _query_dns_google(f'_dmarc.{website.normalized_domain}', 'TXT')
    mx_records = _query_dns_google(website.normalized_domain, 'MX')

    has_spf = any('v=spf1' in t.lower() for t in txt_records)
    has_dmarc = any('v=dmarc1' in t.lower() for t in dmarc_records)

    dns_data = {
        'spf_present': has_spf,
        'dmarc_present': has_dmarc,
        'mx_records': mx_records[:8],
    }

    # Score calculation (weighted transparent checks)
    score = 0
    if parsed.scheme == 'https' and tls_data.get('valid'):
        score += 25
    score += round((present_count / len(SECURITY_HEADERS_SPEC)) * 45)
    if http_redirects_to_https:
        score += 10
    if not mixed_content:
        score += 10
    if has_spf or has_dmarc:
        score += 10

    return SecurityReport.objects.create(
        website=website,
        url=resp.url,
        score=min(100, score),
        security_headers=headers_report,
        tls_data=tls_data,
        dns_data=dns_data,
        cookie_audit=cookie_audit,
        audit_results={
            'https_enabled': parsed.scheme == 'https',
            'http_redirects_to_https': http_redirects_to_https,
            'mixed_content': mixed_content,
            'missing_headers': missing_items,
            'headers_present_count': present_count,
            'headers_total_count': len(SECURITY_HEADERS_SPEC),
            'disclaimer': 'Passive public configuration scan only; does not perform penetration testing or guarantee absence of vulnerabilities.',
        },
    )
