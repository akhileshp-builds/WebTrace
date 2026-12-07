import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests

WAYBACK_CDX_URL = 'https://web.archive.org/cdx/search/cdx'
WAYBACK_WEB_URL = 'https://web.archive.org/web'
REQUEST_HEADERS = {
    'User-Agent': 'WebTrace/1.0 (+https://webtrace.local)',
    'Accept': 'application/json',
}


def _parse_wayback_timestamp(ts: str) -> Optional[datetime]:
    if not ts or len(ts) < 8:
        return None
    padded = ts.ljust(14, '0')[:14]
    try:
        return datetime.strptime(padded, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def search_wayback_snapshots(
    url: str,
    limit: int = 150,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    collapse: str = 'timestamp:8',
) -> List[Dict[str, Any]]:
    """Query Internet Archive Wayback Machine CDX API for historical captures of a URL."""
    params = {
        'url': url,
        'output': 'json',
        'fl': 'urlkey,timestamp,original,mimetype,statuscode,digest,length',
        'limit': limit,
        'collapse': collapse,
    }
    if date_from:
        params['from'] = date_from.replace('-', '')
    if date_to:
        params['to'] = date_to.replace('-', '')

    resp = requests.get(WAYBACK_CDX_URL, params=params, headers=REQUEST_HEADERS, timeout=15)
    resp.raise_for_status()
    rows = resp.json()
    if not rows or len(rows) < 2:
        return []

    headers = rows[0]
    results = []
    seen_keys = set()

    for row in rows[1:]:
        record = dict(zip(headers, row))
        ts = record.get('timestamp', '')
        original = record.get('original', url)
        digest = record.get('digest', '')
        dt = _parse_wayback_timestamp(ts)
        if not dt:
            continue

        dedup_key = f'{ts}:{original}'
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        raw_status = record.get('statuscode', '')
        try:
            status_code = int(raw_status) if raw_status and raw_status != '-' else None
        except ValueError:
            status_code = None

        availability = 'available' if (status_code is None or 200 <= status_code < 400) else 'partially_available'
        snap_hash = hashlib.sha1(dedup_key.encode()).hexdigest()[:12]

        results.append({
            'snapshot_id': f'wayback:{ts}:{snap_hash}',
            'provider': 'wayback',
            'original_url': original,
            'normalized_url': url,
            'captured_at': dt.isoformat(),
            'capture_date': dt.strftime('%Y-%m-%d'),
            'timestamp': ts,
            'status_code': status_code,
            'mime_type': record.get('mimetype') or 'text/html',
            'digest': digest,
            'archived_url': f'{WAYBACK_WEB_URL}/{ts}/{original}',
            'snapshot_type': 'historical_archive',
            'availability_status': availability,
            'raw_metadata': record,
        })

    return results


def discover_wayback_urls(domain: str, limit: int = 120) -> List[Dict[str, Any]]:
    """Discover archived inner-page URLs under a domain using Wayback CDX prefix matching."""
    params = {
        'url': f'{domain}/*',
        'output': 'json',
        'fl': 'urlkey,timestamp,original,mimetype,statuscode,digest',
        'collapse': 'urlkey',
        'filter': 'mimetype:text/html',
        'limit': limit,
    }
    resp = requests.get(WAYBACK_CDX_URL, params=params, headers=REQUEST_HEADERS, timeout=15)
    resp.raise_for_status()
    rows = resp.json()
    if not rows or len(rows) < 2:
        return []

    headers = rows[0]
    discovered = []
    for row in rows[1:]:
        record = dict(zip(headers, row))
        original = record.get('original', '')
        if not original:
            continue
        dt = _parse_wayback_timestamp(record.get('timestamp', ''))
        discovered.append({
            'url': original,
            'discovery_source': 'wayback',
            'captured_at': dt.isoformat() if dt else None,
            'status_code': record.get('statuscode'),
        })
    return discovered
