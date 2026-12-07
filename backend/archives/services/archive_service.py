import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from django.db import transaction
from django.utils.dateparse import parse_datetime

from snapshots.models import Snapshot
from websites.models import TrackedPath, Website
from .arquivo_service import search_arquivo_snapshots
from .commoncrawl_service import search_commoncrawl_snapshots
from .wayback_service import search_wayback_snapshots


EXTERNAL_ARCHIVE_LINKS = [
    {
        'id': 'archive_today',
        'name': 'archive.today',
        'url_template': 'https://archive.today/{encoded_url}',
        'description': 'External archive lookup link (manual inspection)',
    },
    {
        'id': 'archive_ph',
        'name': 'archive.ph',
        'url_template': 'https://archive.ph/{encoded_url}',
        'description': 'External archive mirror lookup link (manual inspection)',
    },
]


def get_external_archive_links(url: str) -> List[Dict[str, str]]:
    encoded = quote(url, safe=':/')
    return [
        {
            'id': item['id'],
            'name': item['name'],
            'url': item['url_template'].format(encoded_url=encoded),
            'description': item['description'],
        }
        for item in EXTERNAL_ARCHIVE_LINKS
    ]


def query_all_archive_providers(
    url: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Query Wayback Machine, Arquivo.pt, and Common Crawl concurrently.
    Never fails the entire request if one provider errors out.
    """
    providers = {
        'wayback': lambda: search_wayback_snapshots(url, date_from=date_from, date_to=date_to),
        'arquivo': lambda: search_arquivo_snapshots(url),
        'commoncrawl': lambda: search_commoncrawl_snapshots(url),
    }

    provider_statuses: Dict[str, Dict[str, Any]] = {}
    all_snapshots: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=3) as executor:
        future_map = {}
        start_times = {}
        for name, fn in providers.items():
            start_times[name] = time.monotonic()
            future_map[executor.submit(fn)] = name

        for future in as_completed(future_map):
            name = future_map[future]
            elapsed_ms = int((time.monotonic() - start_times[name]) * 1000)
            try:
                items = future.result()
                all_snapshots.extend(items)
                provider_statuses[name] = {
                    'provider': name,
                    'status': 'ok',
                    'count': len(items),
                    'latency_ms': elapsed_ms,
                    'message': f'Found {len(items)} records.' if items else 'No archived records found.',
                }
            except Exception as exc:
                provider_statuses[name] = {
                    'provider': name,
                    'status': 'error',
                    'count': 0,
                    'latency_ms': elapsed_ms,
                    'message': f'{name.title()} is temporarily unavailable: {str(exc)[:140]}',
                }

    all_snapshots.sort(key=lambda s: s.get('captured_at', ''), reverse=True)

    return {
        'snapshots': all_snapshots,
        'provider_statuses': provider_statuses,
        'external_links': get_external_archive_links(url),
    }


def persist_archive_snapshots(
    website: Website,
    tracked_path: TrackedPath,
    unified_snapshots: List[Dict[str, Any]],
) -> int:
    """
    Persist discovered external archive snapshots into PostgreSQL without duplicating
    existing (provider, timestamp, tracked_path) records.
    """
    if not unified_snapshots:
        return 0

    existing_keys = set(
        Snapshot.objects.filter(tracked_path=tracked_path)
        .values_list('provider', 'timestamp')
    )

    to_create = []
    for item in unified_snapshots:
        provider = item['provider']
        ts = item.get('timestamp', '')
        if (provider, ts) in existing_keys:
            continue
        existing_keys.add((provider, ts))

        dt = parse_datetime(item['captured_at'])
        if dt is None:
            continue
        capture_date = dt.date()

        to_create.append(
            Snapshot(
                website=website,
                tracked_path=tracked_path,
                provider=provider,
                snapshot_type='historical_archive',
                original_url=item.get('original_url', tracked_path.normalized_url)[:2048],
                normalized_url=item.get('normalized_url', tracked_path.normalized_url)[:2048],
                archived_url=item.get('archived_url', '')[:2048],
                captured_at=dt,
                capture_date=capture_date,
                timestamp=ts[:32],
                status_code=item.get('status_code'),
                mime_type=(item.get('mime_type') or 'text/html')[:128],
                digest=(item.get('digest') or '')[:128],
                page_metadata={'raw_provider_metadata': item.get('raw_metadata', {})},
                availability_status=item.get('availability_status', 'available'),
                capture_status='success',
            )
        )

    if to_create:
        with transaction.atomic():
            Snapshot.objects.bulk_create(to_create, ignore_conflicts=True)

    return len(to_create)
