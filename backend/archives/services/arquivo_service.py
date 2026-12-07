import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests

ARQUIVO_TEXTSEARCH_URL = 'https://arquivo.pt/textsearch'
REQUEST_HEADERS = {
    'User-Agent': 'WebTrace/1.0 (+https://webtrace.local)',
    'Accept': 'application/json',
}


def _parse_arquivo_timestamp(ts: str) -> Optional[datetime]:
    if not ts or len(ts) < 8:
        return None
    padded = str(ts).ljust(14, '0')[:14]
    try:
        return datetime.strptime(padded, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def search_arquivo_snapshots(url: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Query Arquivo.pt versionHistory endpoint for historical captures of a URL."""
    params = {
        'versionHistory': url,
        'maxItems': min(limit, 100),
    }
    resp = requests.get(ARQUIVO_TEXTSEARCH_URL, params=params, headers=REQUEST_HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    items = data.get('response_items') or []

    results = []
    seen = set()
    for item in items:
        ts = str(item.get('tstamp') or '')
        original = item.get('originalURL') or url
        dt = _parse_arquivo_timestamp(ts)
        if not dt:
            continue

        dedup_key = f'{ts}:{original}'
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        raw_status = item.get('statusCode')
        try:
            status_code = int(raw_status) if raw_status is not None else None
        except (TypeError, ValueError):
            status_code = None

        archived_url = item.get('linkToNoFrame') or item.get('linkToArchive') or ''
        snap_hash = hashlib.sha1(dedup_key.encode()).hexdigest()[:12]

        results.append({
            'snapshot_id': f'arquivo:{ts}:{snap_hash}',
            'provider': 'arquivo',
            'original_url': original,
            'normalized_url': url,
            'captured_at': dt.isoformat(),
            'capture_date': dt.strftime('%Y-%m-%d'),
            'timestamp': ts,
            'status_code': status_code,
            'mime_type': item.get('mimeType') or 'text/html',
            'digest': item.get('digest') or '',
            'archived_url': archived_url,
            'snapshot_type': 'historical_archive',
            'availability_status': 'available' if archived_url else 'metadata_only',
            'raw_metadata': {
                'title': item.get('title', ''),
                'collection': item.get('collection', ''),
                'linkToArchive': item.get('linkToArchive', ''),
                'linkToNoFrame': item.get('linkToNoFrame', ''),
            },
        })

    return results


def discover_arquivo_urls(domain: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Discover archived pages for a domain via Arquivo.pt siteSearch."""
    params = {
        'siteSearch': domain,
        'maxItems': min(limit, 50),
    }
    resp = requests.get(ARQUIVO_TEXTSEARCH_URL, params=params, headers=REQUEST_HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    items = data.get('response_items') or []

    discovered = []
    seen_urls = set()
    for item in items:
        original = item.get('originalURL') or ''
        if not original or original in seen_urls:
            continue
        seen_urls.add(original)
        dt = _parse_arquivo_timestamp(str(item.get('tstamp') or ''))
        discovered.append({
            'url': original,
            'title': item.get('title', ''),
            'discovery_source': 'arquivo',
            'captured_at': dt.isoformat() if dt else None,
        })
    return discovered
