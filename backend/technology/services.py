import socket
import ssl
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from security.url_security_service import safe_http_get
from websites.models import Website
from .models import TechnologyProfile


def _query_dns_google(domain: str, record_type: str) -> List[str]:
    try:
        resp = requests.get(
            'https://dns.google/resolve',
            params={'name': domain, 'type': record_type},
            timeout=5,
        )
        if resp.status_code != 200:
            return []
        answers = resp.json().get('Answer') or []
        return [str(a.get('data', '')).strip() for a in answers if a.get('data')]
    except Exception:
        return []


def _fetch_rdap_info(domain: str) -> Dict[str, Any]:
    try:
        resp = requests.get(f'https://rdap.org/domain/{domain}', timeout=8)
        if resp.status_code != 200:
            return {'available': False, 'note': 'RDAP record unavailable or privacy-protected.'}
        data = resp.json()
        events = {e.get('eventAction'): e.get('eventDate') for e in data.get('events') or []}
        registrar = ''
        for ent in data.get('entities') or []:
            if 'registrar' in (ent.get('roles') or []):
                vcard = ent.get('vcardArray') or []
                if len(vcard) >= 2:
                    for row in vcard[1]:
                        if row and row[0] == 'fn':
                            registrar = str(row[3])
                            break
        nameservers = [ns.get('ldhName') for ns in data.get('nameservers') or [] if ns.get('ldhName')]
        return {
            'available': True,
            'registration_date': events.get('registration'),
            'expiration_date': events.get('expiration'),
            'last_changed_date': events.get('last changed'),
            'registrar': registrar or 'Privacy-protected / Not disclosed',
            'nameservers': nameservers[:10],
        }
    except Exception:
        return {'available': False, 'note': 'RDAP lookup unavailable.'}


def _fetch_tls_info(hostname: str) -> Dict[str, Any]:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=6) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                issuer = dict(x[0] for x in cert.get('issuer', ()))
                subject = dict(x[0] for x in cert.get('subject', ()))
                not_after = cert.get('notAfter', '')
                not_before = cert.get('notBefore', '')
                days_remaining = None
                if not_after:
                    exp_dt = datetime.strptime(not_after, '%b %d %H:%M:%S %Y %Z')
                    days_remaining = (exp_dt - datetime.utcnow()).days
                return {
                    'valid': True,
                    'issuer': issuer.get('organizationName') or issuer.get('commonName') or '',
                    'subject': subject.get('commonName') or hostname,
                    'valid_from': not_before,
                    'valid_until': not_after,
                    'days_remaining': days_remaining,
                    'protocol': ssock.version(),
                }
    except Exception as exc:
        return {'valid': False, 'error': str(exc)[:140]}


def collect_domain_intelligence(domain: str, final_url: str, headers: Dict[str, str]) -> Dict[str, Any]:
    """Collect public DNS records, RDAP registration metadata, TLS certificate, and public IP."""
    with ThreadPoolExecutor(max_workers=6) as ex:
        f_a = ex.submit(_query_dns_google, domain, 'A')
        f_aaaa = ex.submit(_query_dns_google, domain, 'AAAA')
        f_mx = ex.submit(_query_dns_google, domain, 'MX')
        f_ns = ex.submit(_query_dns_google, domain, 'NS')
        f_txt = ex.submit(_query_dns_google, domain, 'TXT')
        f_cname = ex.submit(_query_dns_google, domain, 'CNAME')
        f_rdap = ex.submit(_fetch_rdap_info, domain)
        f_tls = ex.submit(_fetch_tls_info, urlparse(final_url).hostname or domain)

    a_recs = f_a.result()
    server_header = headers.get('server', '')
    cdn_indicators = []
    lower_hdrs = {k.lower(): v.lower() for k, v in headers.items()}
    if 'cf-ray' in lower_hdrs or 'cloudflare' in lower_hdrs.get('server', ''):
        cdn_indicators.append('Cloudflare')
    if 'x-vercel-id' in lower_hdrs:
        cdn_indicators.append('Vercel')
    if 'x-nf-request-id' in lower_hdrs:
        cdn_indicators.append('Netlify')
    if 'x-amz-cf-id' in lower_hdrs or 'cloudfront' in lower_hdrs.get('via', ''):
        cdn_indicators.append('Amazon CloudFront')
    if 'akamai' in lower_hdrs.get('server', '') or 'x-akamai-transformed' in lower_hdrs:
        cdn_indicators.append('Akamai')

    return {
        'domain': domain,
        'public_ips': a_recs,
        'dns': {
            'A': a_recs,
            'AAAA': f_aaaa.result(),
            'CNAME': f_cname.result(),
            'MX': f_mx.result(),
            'NS': f_ns.result(),
            'TXT': f_txt.result()[:12],
        },
        'rdap': f_rdap.result(),
        'tls': f_tls.result(),
        'server_header': server_header or 'Not disclosed',
        'cdn_indicators': cdn_indicators,
        'redirect_destination': final_url,
    }


def detect_technologies(website: Website, url: str) -> TechnologyProfile:
    """Detect frontend, CMS, analytics, infrastructure, payment, and backend indicator technologies."""
    resp = safe_http_get(url, timeout=14)
    html = resp.text
    headers = {k.lower(): v for k, v in resp.headers.items()}
    cookies_str = ' '.join(resp.cookies.keys()).lower()
    soup = BeautifulSoup(html, 'lxml')

    scripts = ' '.join(s.get('src', '') for s in soup.find_all('script', src=True)).lower()
    links = ' '.join(l.get('href', '') for l in soup.find_all('link', href=True)).lower()
    meta_gen = ''
    gen_tag = soup.find('meta', attrs={'name': 'generator'})
    if gen_tag:
        meta_gen = (gen_tag.get('content') or '').lower()
    html_lower = html[:200000].lower()

    detected: List[Dict[str, str]] = []

    def _add(name: str, category: str, evidence: str, confidence: str):
        if not any(d['name'] == name for d in detected):
            detected.append({
                'name': name,
                'category': category,
                'evidence': evidence,
                'confidence': confidence,
            })

    # Frontend
    if '/_next/' in html_lower or '__next' in html_lower:
        _add('Next.js', 'Frontend', '/_next/ static assets or __NEXT_DATA__', 'High')
    if 'react' in scripts or 'data-reactroot' in html_lower or '/_next/' in html_lower:
        _add('React', 'Frontend', 'React DOM / Next.js markers', 'Medium' if '/_next/' not in html_lower else 'High')
    if '/_nuxt/' in html_lower or 'window.__nuxt__' in html_lower:
        _add('Nuxt', 'Frontend', '/_nuxt/ or __NUXT__ state', 'High')
    if 'vue' in scripts or 'data-v-' in html_lower:
        _add('Vue.js', 'Frontend', 'Vue scoped attributes or script', 'Medium')
    if 'ng-version' in html_lower or 'angular' in scripts:
        _add('Angular', 'Frontend', 'ng-version attribute or Angular bundle', 'High')
    if 'svelte' in scripts or 'svelte-' in html_lower:
        _add('Svelte', 'Frontend', 'Svelte class/script markers', 'Medium')
    if 'jquery' in scripts:
        _add('jQuery', 'Frontend', 'jQuery script reference', 'High')
    if 'bootstrap' in links or 'bootstrap' in scripts:
        _add('Bootstrap', 'Frontend', 'Bootstrap CSS/JS reference', 'High')
    if 'tailwind' in links or ('tw-' in html_lower and 'flex' in html_lower):
        _add('Tailwind CSS', 'Frontend', 'Tailwind stylesheet or utility patterns', 'Medium')

    # CMS
    if 'wp-content' in html_lower or 'wordpress' in meta_gen:
        _add('WordPress', 'CMS', 'wp-content path or meta generator', 'High')
    if 'cdn.shopify.com' in html_lower or 'shopify' in headers.get('x-shopid', ''):
        _add('Shopify', 'CMS', 'cdn.shopify.com assets', 'High')
    if 'drupal' in meta_gen or '/sites/default/files' in html_lower:
        _add('Drupal', 'CMS', 'Drupal generator or asset path', 'High')
    if 'webflow' in meta_gen or 'website-files.com' in html_lower:
        _add('Webflow', 'CMS', 'Webflow generator or CDN', 'High')
    if 'wix.com' in html_lower or 'wixstatic.com' in html_lower:
        _add('Wix', 'CMS', 'wixstatic.com asset references', 'High')

    # Backend indicators (explicitly marked as indicators, never claimed with certainty from frontend alone)
    if 'csrftoken' in cookies_str or 'django' in headers.get('x-powered-by', '').lower():
        _add('Django (Indicator)', 'Backend Indicator', 'csrftoken cookie pattern', 'Low')
    if 'laravel_session' in cookies_str:
        _add('Laravel (Indicator)', 'Backend Indicator', 'laravel_session cookie', 'Medium')
    if 'express' in headers.get('x-powered-by', '').lower():
        _add('Express', 'Backend Indicator', 'X-Powered-By: Express header', 'High')
    if 'asp.net' in headers.get('x-powered-by', '').lower() or 'asp.net' in headers.get('x-aspnet-version', '').lower():
        _add('ASP.NET', 'Backend Indicator', 'ASP.NET response header', 'High')
    if 'php' in headers.get('x-powered-by', '').lower() or 'phpsessid' in cookies_str:
        _add('PHP', 'Backend Indicator', 'X-Powered-By / PHPSESSID', 'High')

    # Analytics & Marketing
    if 'googletagmanager.com/gtag' in html_lower or 'google-analytics.com' in html_lower:
        _add('Google Analytics', 'Analytics', 'gtag.js / google-analytics.com', 'High')
    if 'googletagmanager.com/gtm.js' in html_lower:
        _add('Google Tag Manager', 'Analytics', 'gtm.js container script', 'High')
    if 'clarity.ms' in html_lower:
        _add('Microsoft Clarity', 'Analytics', 'clarity.ms tracking script', 'High')
    if 'static.hotjar.com' in html_lower:
        _add('Hotjar', 'Analytics', 'static.hotjar.com script', 'High')
    if 'connect.facebook.net' in html_lower or 'fbq(' in html_lower:
        _add('Meta Pixel', 'Marketing', 'connect.facebook.net / fbq', 'High')
    if 'googleadservices.com' in html_lower:
        _add('Google Ads', 'Marketing', 'googleadservices.com conversion script', 'High')

    # Payments
    if 'js.stripe.com' in html_lower:
        _add('Stripe', 'Payments', 'js.stripe.com SDK', 'High')
    if 'checkout.razorpay.com' in html_lower:
        _add('Razorpay', 'Payments', 'checkout.razorpay.com SDK', 'High')
    if 'paypal.com/sdk' in html_lower:
        _add('PayPal', 'Payments', 'paypal.com/sdk script', 'High')

    # Infrastructure
    if 'cf-ray' in headers or 'cloudflare' in headers.get('server', '').lower():
        _add('Cloudflare', 'Infrastructure', 'cf-ray / Cloudflare server header', 'High')
    if 'x-vercel-id' in headers:
        _add('Vercel', 'Infrastructure', 'x-vercel-id header', 'High')
    if 'x-nf-request-id' in headers:
        _add('Netlify', 'Infrastructure', 'x-nf-request-id header', 'High')
    if 'x-amz-cf-id' in headers or 'amazonaws.com' in html_lower:
        _add('AWS', 'Infrastructure', 'CloudFront / AWS asset headers', 'Medium')

    domain_intel = collect_domain_intelligence(website.normalized_domain, resp.url, resp.headers)

    cms_match = next((d['name'] for d in detected if d['category'] == 'CMS'), '')
    fw_match = next((d['name'] for d in detected if d['category'] == 'Frontend'), '')
    analytics_list = [d['name'] for d in detected if d['category'] == 'Analytics']

    return TechnologyProfile.objects.create(
        website=website,
        url=resp.url,
        detected_technologies=detected,
        domain_intelligence=domain_intel,
        detected_cms=cms_match,
        detected_framework=fw_match,
        detected_analytics=analytics_list,
    )
