import difflib
from typing import Any, Dict, List, Optional

import requests
from PIL import Image, ImageChops, ImageStat

from snapshots.capture_service import extract_html_intelligence
from snapshots.models import Snapshot


ALLOWED_ARCHIVE_REPLAY_PREFIXES = (
    'https://web.archive.org/web/',
    'http://web.archive.org/web/',
    'https://arquivo.pt/',
)


def _hydrate_external_snapshot_if_needed(snapshot: Snapshot) -> None:
    """
    If a historical archive snapshot has no extracted_text yet and has a replayable
    archive URL (Wayback / Arquivo.pt), fetch its HTML to enable accurate diffing.
    """
    if snapshot.extracted_text or not snapshot.archived_url:
        return
    if not snapshot.archived_url.startswith(ALLOWED_ARCHIVE_REPLAY_PREFIXES):
        return
    try:
        resp = requests.get(
            snapshot.archived_url,
            headers={'User-Agent': 'WebTrace/1.0 (+https://webtrace.local)'},
            timeout=12,
        )
        if resp.status_code == 200 and len(resp.content) < 4 * 1024 * 1024:
            text, meta = extract_html_intelligence(resp.text, snapshot.original_url)
            existing_meta = dict(snapshot.page_metadata or {})
            existing_meta.update(meta)
            snapshot.extracted_text = text
            snapshot.page_metadata = existing_meta
            snapshot.save(update_fields=['extracted_text', 'page_metadata'])
    except Exception:
        pass


def _compute_visual_diff(snap_a: Snapshot, snap_b: Snapshot) -> Dict[str, Any]:
    if not snap_a.screenshot or not snap_b.screenshot:
        return {
            'available': False,
            'reason': 'One or both snapshots do not have a captured screenshot.',
        }
    try:
        with snap_a.screenshot.open('rb') as fa, snap_b.screenshot.open('rb') as fb:
            img_a = Image.open(fa).convert('RGB')
            img_b = Image.open(fb).convert('RGB')

        # Resize to common comparison dimensions (preserving aspect ratio crop/resize)
        target_size = (min(img_a.width, img_b.width, 1280), min(img_a.height, img_b.height, 1600))
        img_a_r = img_a.resize(target_size)
        img_b_r = img_b.resize(target_size)

        diff_img = ImageChops.difference(img_a_r, img_b_r)
        stat = ImageStat.Stat(diff_img)
        mean_diff = sum(stat.mean) / (3.0 * 255.0)
        pixel_change_pct = round(mean_diff * 100.0, 2)

        return {
            'available': True,
            'pixel_difference_percent': pixel_change_pct,
            'dimensions_a': [img_a.width, img_a.height],
            'dimensions_b': [img_b.width, img_b.height],
        }
    except Exception as exc:
        return {
            'available': False,
            'reason': f'Could not compare screenshots: {str(exc)[:120]}',
        }


def compute_snapshot_diff(snapshot_a: Snapshot, snapshot_b: Snapshot) -> Dict[str, Any]:
    """
    Compute deterministic textual, structural/DOM, metadata, and visual differences
    between two snapshots. Never infers DOM changes from screenshots alone.
    """
    _hydrate_external_snapshot_if_needed(snapshot_a)
    _hydrate_external_snapshot_if_needed(snapshot_b)

    meta_a = snapshot_a.page_metadata or {}
    meta_b = snapshot_b.page_metadata or {}

    text_a = snapshot_a.extracted_text or ''
    text_b = snapshot_b.extracted_text or ''

    has_text_a = bool(text_a.strip())
    has_text_b = bool(text_b.strip())

    lines_a = text_a.splitlines()[:1500]
    lines_b = text_b.splitlines()[:1500]

    if has_text_a and has_text_b:
        matcher = difflib.SequenceMatcher(None, lines_a, lines_b)
        similarity = round(matcher.ratio() * 100.0, 2)
        change_percentage = round(100.0 - similarity, 2)
        raw_diff = list(difflib.unified_diff(lines_a, lines_b, lineterm='', n=1))
        added_lines = [ln[1:] for ln in raw_diff if ln.startswith('+') and not ln.startswith('+++')][:40]
        removed_lines = [ln[1:] for ln in raw_diff if ln.startswith('-') and not ln.startswith('---')][:40]
    else:
        similarity = None
        change_percentage = 0.0
        added_lines = []
        removed_lines = []

    headings_a = {h.get('text', '') for h in meta_a.get('headings', []) if h.get('text')}
    headings_b = {h.get('text', '') for h in meta_b.get('headings', []) if h.get('text')}

    nav_a = set(meta_a.get('nav_links', []))
    nav_b = set(meta_b.get('nav_links', []))

    links_a = {lk.get('href', '') for lk in meta_a.get('links', []) if lk.get('href')}
    links_b = {lk.get('href', '') for lk in meta_b.get('links', []) if lk.get('href')}

    imgs_a = {im.get('src', '') for im in meta_a.get('images', []) if im.get('src')}
    imgs_b = {im.get('src', '') for im in meta_b.get('images', []) if im.get('src')}

    dom_a = meta_a.get('dom_summary', {})
    dom_b = meta_b.get('dom_summary', {})

    visual_diff = _compute_visual_diff(snapshot_a, snapshot_b)

    title_a = meta_a.get('title', '')
    title_b = meta_b.get('title', '')
    desc_a = meta_a.get('meta_description', '')
    desc_b = meta_b.get('meta_description', '')

    verification_notes: List[str] = []
    if not has_text_a or not has_text_b:
        verification_notes.append(
            'Text/DOM extraction is unavailable for one or both snapshots (for example, metadata-only records or blocked fetches).'
        )
    if not visual_diff.get('available'):
        verification_notes.append(visual_diff.get('reason', 'Visual screenshot comparison unavailable.'))

    return {
        'summary_metrics': {
            'text_similarity_percent': similarity,
            'change_percentage': change_percentage,
            'word_count_a': meta_a.get('word_count', len(text_a.split())),
            'word_count_b': meta_b.get('word_count', len(text_b.split())),
            'visual_difference_percent': visual_diff.get('pixel_difference_percent'),
        },
        'confirmed_textual_changes': {
            'available': has_text_a and has_text_b,
            'title_changed': title_a != title_b,
            'title_before': title_a,
            'title_after': title_b,
            'meta_description_changed': desc_a != desc_b,
            'meta_description_before': desc_a,
            'meta_description_after': desc_b,
            'added_lines': added_lines,
            'removed_lines': removed_lines,
        },
        'confirmed_structural_changes': {
            'available': bool(dom_a and dom_b),
            'headings_added': sorted(headings_b - headings_a)[:25],
            'headings_removed': sorted(headings_a - headings_b)[:25],
            'nav_added': sorted(nav_b - nav_a)[:20],
            'nav_removed': sorted(nav_a - nav_b)[:20],
            'links_added_count': len(links_b - links_a),
            'links_removed_count': len(links_a - links_b),
            'images_added_count': len(imgs_b - imgs_a),
            'images_removed_count': len(imgs_a - imgs_b),
            'dom_before': dom_a,
            'dom_after': dom_b,
        },
        'visual_differences': visual_diff,
        'verification_notes': verification_notes,
    }
