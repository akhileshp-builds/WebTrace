import difflib
from collections import Counter
import re
from typing import List

from content_intelligence.models import ContentChangeLog
from snapshots.models import Snapshot
from websites.models import TrackedPath


def _extract_top_terms(text: str, n: int = 8) -> set:
    words = [w for w in re.findall(r'[a-z]{4,}', (text or '').lower())]
    return {w for w, _ in Counter(words).most_common(n)}


def sync_content_evolution_for_path(tracked_path: TrackedPath) -> List[ContentChangeLog]:
    """
    Compare consecutive persisted Snapshots (that have extracted_text) for a TrackedPath
    and record chronological ContentChangeLog entries without duplicating pairs.
    """
    snaps = list(
        Snapshot.objects.filter(tracked_path=tracked_path)
        .exclude(extracted_text='')
        .order_by('captured_at')
    )
    if len(snaps) < 2:
        return list(ContentChangeLog.objects.filter(tracked_path=tracked_path))

    existing_pairs = set(
        ContentChangeLog.objects.filter(tracked_path=tracked_path)
        .values_list('previous_snapshot_id', 'current_snapshot_id')
    )

    to_create: List[ContentChangeLog] = []
    for i in range(1, len(snaps)):
        prev_s = snaps[i - 1]
        curr_s = snaps[i]
        if (prev_s.id, curr_s.id) in existing_pairs:
            continue

        prev_paras = [ln.strip() for ln in (prev_s.extracted_text or '').splitlines() if len(ln.strip().split()) >= 4]
        curr_paras = [ln.strip() for ln in (curr_s.extracted_text or '').splitlines() if len(ln.strip().split()) >= 4]

        prev_set = set(prev_paras)
        curr_set = set(curr_paras)
        added = list(curr_set - prev_set)[:10]
        removed = list(prev_set - curr_set)[:10]

        prev_kw = _extract_top_terms(prev_s.extracted_text)
        curr_kw = _extract_top_terms(curr_s.extracted_text)
        new_kw = sorted(curr_kw - prev_kw)
        removed_kw = sorted(prev_kw - curr_kw)

        meta_prev = prev_s.page_metadata or {}
        meta_curr = curr_s.page_metadata or {}
        title_changed = meta_prev.get('title', '') != meta_curr.get('title', '')

        word_delta = len((curr_s.extracted_text or '').split()) - len((prev_s.extracted_text or '').split())

        if not added and not removed and not title_changed and abs(word_delta) < 5:
            continue

        if added and not removed:
            c_type = 'Content added'
        elif removed and not added:
            c_type = 'Content removed'
        elif new_kw or removed_kw:
            c_type = 'Keyword & content updated'
        else:
            c_type = 'Content modified'

        to_create.append(
            ContentChangeLog(
                tracked_path=tracked_path,
                previous_snapshot=prev_s,
                current_snapshot=curr_s,
                change_type=c_type,
                previous_content='\n'.join(removed[:5])[:2000],
                current_content='\n'.join(added[:5])[:2000],
                change_details={
                    'added_paragraphs_count': len(added),
                    'removed_paragraphs_count': len(removed),
                    'added_samples': added[:4],
                    'removed_samples': removed[:4],
                    'new_keywords': new_kw,
                    'removed_keywords': removed_kw,
                    'title_changed': title_changed,
                    'word_count_delta': word_delta,
                },
            )
        )

    if to_create:
        ContentChangeLog.objects.bulk_create(to_create)

    return list(ContentChangeLog.objects.filter(tracked_path=tracked_path).select_related('previous_snapshot', 'current_snapshot'))
