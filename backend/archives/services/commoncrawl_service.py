import gzip
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests

COLLINFO_URL = 'https://index.commoncrawl.org/collinfo.json'
COMMONCRAWL_DATA_BASE = 'https://data.commoncrawl.org'
REQUEST_HEADERS = {
    'User-Agent': 'WebTrace/1.0 (+https://webtrace.local)',
}

_INDEX_CACHE: Dict[str, Any] = {'expires_at': 0.0, 'indexes': []}


def get_available_indexes(max_indexes: int = 4) -> List[Dict[str, Any]]:
    """Fetch and briefly cache the latest Common Crawl index metadata."""
    now = time.time()
    if _INDEX_CACHE['indexes'] and now < _INDEX_CACHE['expires_at']:
        return _INDEX_CACHE['indexes'][:max_indexes]

    resp = requests.get(COLLINFO_URL, headers=REQUEST_HEADERS, timeout=5)
    resp.raise_for_status()
    indexes = resp.json() or []
    _INDEX_CACHE['indexes'] = indexes
    _INDEX_CACHE['expires_at'] = now + 3600
    return indexes[:max_indexes]


def _parse_cc_timestamp(ts: str) -> Optional[datetime]:
    if not ts or len(ts) < 8:
        return None
    padded = ts.ljust(14, '0')[:14]
    try:
        return datetime.strptime(padded, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def search_commoncrawl_snapshots(url: str, max_indexes: int = 2, limit_per_index: int = 20) -> List[Dict[str, Any]]:
    """Query recent Common Crawl CDX indexes concurrently for matching URL crawl records."""
    indexes = get_available_indexes(max_indexes=max_indexes)
    results = []
    seen = set()

    def _query_one(idx):
        cdx_api = idx.get('cdx-api')
        if not cdx_api:
            return idx, ''
        try:
            resp = requests.get(
                cdx_api,
                params={'url': url, 'output': 'json', 'limit': limit_per_index},
                headers=REQUEST_HEADERS,
                timeout=6,
            )
            if resp.status_code == 404:
                return idx, ''
            resp.raise_for_status()
            return idx, resp.text
        except requests.RequestException:
            return idx, ''

    with ThreadPoolExecutor(max_workers=max(1, len(indexes))) as ex:
        for idx, raw_text in ex.map(_query_one, indexes):
            for line in raw_text.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue

                ts = record.get('timestamp', '')
                original = record.get('url', url)
                dt = _parse_cc_timestamp(ts)
                if not dt:
                    continue

                dedup_key = f'{ts}:{original}'
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)

                try:
                    status_code = int(record.get('status')) if record.get('status') else None
                except (TypeError, ValueError):
                    status_code = None

                filename = record.get('filename', '')
                snap_hash = hashlib.sha1(dedup_key.encode()).hexdigest()[:12]

                # Common Crawl stores raw WARC segments rather than a replayable web proxy
                results.append({
                    'snapshot_id': f'commoncrawl:{ts}:{snap_hash}',
                    'provider': 'commoncrawl',
                    'original_url': original,
                    'normalized_url': url,
                    'captured_at': dt.isoformat(),
                    'capture_date': dt.strftime('%Y-%m-%d'),
                    'timestamp': ts,
                    'status_code': status_code,
                    'mime_type': record.get('mime') or 'text/html',
                    'digest': record.get('digest') or '',
                    'archived_url': f'{COMMONCRAWL_DATA_BASE}/{filename}' if filename else '',
                    'snapshot_type': 'historical_archive',
                    'availability_status': 'metadata_only',
                    'raw_metadata': {
                        'index_id': idx.get('id'),
                        'index_name': idx.get('name'),
                        'filename': filename,
                        'offset': record.get('offset'),
                        'length': record.get('length'),
                        'note': 'Raw WARC archive record (not a directly replayable webpage).',
                    },
                })

    return results


def discover_commoncrawl_urls(domain: str, limit: int = 60) -> List[Dict[str, Any]]:
    """Discover URLs under a domain from the latest Common Crawl index."""
    indexes = get_available_indexes(max_indexes=1)
    if not indexes:
        return []
    cdx_api = indexes[0].get('cdx-api')
    if not cdx_api:
        return []

    resp = requests.get(
        cdx_api,
        params={'url': f'{domain}/*', 'output': 'json', 'limit': limit},
        headers=REQUEST_HEADERS,
        timeout=15,
    )
    if resp.status_code == 404:
        return []
    resp.raise_for_status()

    discovered = []
    seen = set()
    for line in resp.text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        target_url = record.get('url', '')
        if not target_url or target_url in seen:
            continue
        seen.add(target_url)
        dt = _parse_cc_timestamp(record.get('timestamp', ''))
        discovered.append({
            'url': target_url,
            'discovery_source': 'commoncrawl',
            'captured_at': dt.isoformat() if dt else None,
        })
    return discovered


def fetch_warc_record_preview(filename: str, offset: int, length: int) -> str:
    """
    Fetch and decompress a specific WARC record from Common Crawl S3 via HTTP Range request.
    Returns decoded HTTP body snippet (up to 150 KB) or raises on error.
    """
    if not filename or length <= 0 or length > 5 * 1024 * 1024:
        raise ValueError('Invalid WARC record range parameters.')

    byte_end = offset + length - 1
    resp = requests.get(
        f'{COMMONCRAWL_DATA_BASE}/{filename}',
        headers={
            **REQUEST_HEADERS,
            'Range': f'bytes={offset}-{byte_end}',
        },
        timeout=15,
    )
    resp.raise_for_status()
    raw_bytes = gzip.decompress(resp.content)
    text = raw_bytes.decode('utf-8', errors='replace')
    # Split WARC header + HTTP response header from HTML body
    parts = text.split('\r\n\r\n', 2)
    body = parts[2] if len(parts) >= 3 else text
    return body[:150000]
