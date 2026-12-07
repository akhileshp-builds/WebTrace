import ipaddress
import socket
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse, urlunparse, urljoin

import requests
from django.conf import settings


BLOCKED_HOSTNAMES = {
    'localhost',
    'localhost.localdomain',
    'ip6-localhost',
    'ip6-loopback',
    'metadata.google.internal',
    'metadata',
    '169.254.169.254',
    '100.100.100.200',
    '0.0.0.0',
}

BLOCKED_SUFFIXES = ('.local', '.internal', '.localhost', '.arpa')


class URLSecurityError(ValueError):
    """Raised when a URL fails SSRF or structural validation."""


@dataclass
class NormalizedURL:
    original_url: str
    normalized_url: str
    scheme: str
    domain: str
    normalized_domain: str
    path: str
    is_homepage: bool


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if ip_obj.version == 6 and ip_obj.ipv4_mapped:
        ip_obj = ip_obj.ipv4_mapped

    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    )


def validate_url_safety(url: str, resolve_dns: bool = True) -> str:
    """
    Validate that a URL is HTTP/HTTPS and does not target localhost,
    private networks, link-local, or cloud metadata endpoints.
    Returns the cleaned URL or raises URLSecurityError.
    """
    if not url or not isinstance(url, str):
        raise URLSecurityError('Please provide a valid URL.')

    raw = url.strip()
    if len(raw) > 2048:
        raise URLSecurityError('URL exceeds maximum allowed length (2048 characters).')

    if '://' not in raw:
        raw = f'https://{raw}'

    parsed = urlparse(raw)
    scheme = (parsed.scheme or '').lower()
    if scheme not in ('http', 'https'):
        raise URLSecurityError('Only HTTP and HTTPS protocols are permitted.')

    if parsed.username or parsed.password:
        raise URLSecurityError('URLs containing embedded credentials are not allowed.')

    hostname = (parsed.hostname or '').strip().lower().rstrip('.')
    if not hostname:
        raise URLSecurityError('URL must contain a valid hostname.')

    if hostname in BLOCKED_HOSTNAMES or any(hostname.endswith(sfx) for sfx in BLOCKED_SUFFIXES):
        raise URLSecurityError(f'Access to host "{hostname}" is restricted for security reasons.')

    # Reject raw IP literals that are non-public
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        if _is_forbidden_ip(str(ip_literal)):
            raise URLSecurityError('Access to private or reserved IP addresses is not permitted.')
    elif '.' not in hostname:
        # Not an IP literal; must contain at least one dot for a public domain
        raise URLSecurityError('Please enter a valid public domain name (e.g. apple.com).')

    if parsed.port and parsed.port not in (80, 443):
        raise URLSecurityError('Only standard HTTP (80) and HTTPS (443) ports are permitted.')

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if scheme == 'https' else 80), proto=socket.IPPROTO_TCP)
        except socket.gaierror as exc:
            raise URLSecurityError(f'Could not resolve domain "{hostname}".') from exc

        if not addr_info:
            raise URLSecurityError(f'No DNS records found for "{hostname}".')

        for entry in addr_info:
            ip_str = entry[4][0].split('%')[0]
            if _is_forbidden_ip(ip_str):
                raise URLSecurityError('Target domain resolves to a restricted internal or private IP address.')

    clean_path = parsed.path or '/'
    normalized = urlunparse((scheme, parsed.netloc.lower(), clean_path, '', parsed.query, ''))
    return normalized


def normalize_user_url(raw_url: str, resolve_dns: bool = False) -> NormalizedURL:
    """Normalize a user-submitted domain or URL into canonical components."""
    validated = validate_url_safety(raw_url, resolve_dns=resolve_dns)
    parsed = urlparse(validated)
    hostname = (parsed.hostname or '').lower()
    normalized_domain = hostname[4:] if hostname.startswith('www.') else hostname

    path = parsed.path or '/'
    if path != '/' and path.endswith('/'):
        path = path.rstrip('/')
    if parsed.query:
        full_path = f'{path}?{parsed.query}'
    else:
        full_path = path

    is_homepage = full_path == '/'
    normalized_url = urlunparse((parsed.scheme, parsed.netloc.lower(), path, '', parsed.query, ''))

    return NormalizedURL(
        original_url=raw_url.strip(),
        normalized_url=normalized_url,
        scheme=parsed.scheme,
        domain=hostname,
        normalized_domain=normalized_domain,
        path=full_path,
        is_homepage=is_homepage,
    )


def safe_http_get(
    url: str,
    timeout: int = 12,
    max_bytes: Optional[int] = None,
    max_redirects: int = 4,
    headers: Optional[dict] = None,
) -> requests.Response:
    """
    Perform an SSRF-safe HTTP GET request with manual redirect revalidation
    and response size capping.
    """
    max_size = max_bytes or getattr(settings, 'MAX_FETCH_SIZE_BYTES', 5 * 1024 * 1024)
    req_headers = {
        'User-Agent': 'WebTraceBot/1.0 (+https://webtrace.local; Website History & Change Intelligence)',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    }
    if headers:
        req_headers.update(headers)

    current_url = validate_url_safety(url, resolve_dns=True)

    for _ in range(max_redirects + 1):
        resp = requests.get(
            current_url,
            headers=req_headers,
            timeout=timeout,
            allow_redirects=False,
            stream=True,
        )
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get('Location')
            resp.close()
            if not location:
                raise URLSecurityError('Redirect response missing Location header.')
            next_url = urljoin(current_url, location)
            current_url = validate_url_safety(next_url, resolve_dns=True)
            continue

        # Read up to max_size bytes
        chunks = []
        total = 0
        for chunk in resp.iter_content(chunk_size=16384):
            if chunk:
                total += len(chunk)
                if total > max_size:
                    resp.close()
                    raise URLSecurityError(f'Response size exceeds limit of {max_size} bytes.')
                chunks.append(chunk)
        resp._content = b''.join(chunks)
        return resp

    raise URLSecurityError('Too many redirects while fetching target URL.')
