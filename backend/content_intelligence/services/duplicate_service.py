import hashlib
import re
from collections import defaultdict
from typing import Dict, List, Set, Tuple

from content_intelligence.models import (
    ContentAnalysis,
    DuplicateContentFinding,
    ExtractedPageContent,
)


def _shingles(text: str, k: int = 4) -> Set[str]:
    words = re.findall(r'[a-z0-9]{2,}', (text or '').lower())
    if len(words) < k:
        return set(words)
    return {' '.join(words[i:i + k]) for i in range(len(words) - k + 1)}


def _simhash_similarity(hex_a: str, hex_b: str) -> float:
    if not hex_a or not hex_b:
        return 0.0
    xor_val = int(hex_a, 16) ^ int(hex_b, 16)
    diff_bits = xor_val.bit_count()
    return round((1.0 - diff_bits / 64.0) * 100.0, 2)


def _jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    if not set_a or not set_b:
        return 0.0
    inter = len(set_a & set_b)
    union = len(set_a | set_b)
    return round((inter / union) * 100.0, 2) if union else 0.0


def _norm_para(p: str) -> str:
    return re.sub(r'\s+', ' ', (p or '').lower()).strip()


def run_internal_duplicate_detection(analysis: ContentAnalysis) -> List[DuplicateContentFinding]:
    """
    Detect exact duplicates (SHA-256), near duplicates (SimHash + 4-shingle Jaccard),
    duplicate metadata (titles/descriptions), repeated paragraphs, and thin content.
    """
    pages = list(
        ExtractedPageContent.objects.filter(
            content_analysis=analysis, extraction_status__in=('success', 'partial')
        ).select_related('tracked_path')
    )
    findings: List[DuplicateContentFinding] = []

    # 1. Thin content check (< 150 words)
    for page in pages:
        if page.word_count < 150:
            findings.append(
                DuplicateContentFinding(
                    content_analysis=analysis,
                    page_a=page.tracked_path,
                    page_b=None,
                    matching_text=page.extracted_text[:400],
                    matching_paragraphs_count=0,
                    similarity_percentage=0.0,
                    detection_method='thin_content',
                    severity='medium' if page.word_count > 30 else 'high',
                    suggested_action=f'Page has only {page.word_count} words. Expand unique, substantive content or consolidate.',
                )
            )

    # 2. Duplicate Titles & Meta Descriptions
    by_title: Dict[str, List[ExtractedPageContent]] = defaultdict(list)
    by_desc: Dict[str, List[ExtractedPageContent]] = defaultdict(list)
    for p in pages:
        if p.page_title.strip():
            by_title[p.page_title.strip().lower()].append(p)
        if p.meta_description.strip():
            by_desc[p.meta_description.strip().lower()].append(p)

    for title_val, group in by_title.items():
        if len(group) > 1:
            for i in range(len(group) - 1):
                findings.append(
                    DuplicateContentFinding(
                        content_analysis=analysis,
                        page_a=group[i].tracked_path,
                        page_b=group[i + 1].tracked_path,
                        matching_text=f'Duplicate Title: "{group[i].page_title}"',
                        matching_paragraphs_count=0,
                        similarity_percentage=100.0,
                        detection_method='metadata_exact',
                        severity='medium',
                        suggested_action='Write unique, intent-specific <title> tags for each page.',
                    )
                )

    for desc_val, group in by_desc.items():
        if len(group) > 1:
            for i in range(len(group) - 1):
                findings.append(
                    DuplicateContentFinding(
                        content_analysis=analysis,
                        page_a=group[i].tracked_path,
                        page_b=group[i + 1].tracked_path,
                        matching_text=f'Duplicate Meta Description: "{group[i].meta_description[:180]}"',
                        matching_paragraphs_count=0,
                        similarity_percentage=100.0,
                        detection_method='metadata_exact',
                        severity='low',
                        suggested_action='Differentiate meta descriptions to reflect each page’s specific focus.',
                    )
                )

    # 3. Pairwise Exact & Near-Duplicate Content Comparison
    page_shingles = {p.id: _shingles(p.extracted_text) for p in pages}
    page_para_hashes: Dict[int, Dict[str, str]] = {}
    for p in pages:
        ph_map = {}
        for para in (p.paragraphs or []):
            np = _norm_para(para)
            if len(np.split()) >= 6:
                h = hashlib.sha256(np.encode('utf-8')).hexdigest()
                ph_map[h] = para
        page_para_hashes[p.id] = ph_map

    for i in range(len(pages)):
        for j in range(i + 1, len(pages)):
            pa = pages[i]
            pb = pages[j]

            shared_hashes = set(page_para_hashes[pa.id].keys()) & set(page_para_hashes[pb.id].keys())
            shared_count = len(shared_hashes)
            sample_match = ''
            if shared_hashes:
                first_h = next(iter(shared_hashes))
                sample_match = page_para_hashes[pa.id][first_h][:500]

            if pa.content_hash and pa.content_hash == pb.content_hash and pa.word_count >= 25:
                findings.append(
                    DuplicateContentFinding(
                        content_analysis=analysis,
                        page_a=pa.tracked_path,
                        page_b=pb.tracked_path,
                        matching_text=sample_match or pa.extracted_text[:500],
                        matching_paragraphs_count=max(shared_count, 1),
                        similarity_percentage=100.0,
                        detection_method='sha256_exact',
                        severity='high',
                        suggested_action='Exact duplicate content detected. Add canonical tags or consolidate overlapping pages.',
                    )
                )
                continue

            jaccard = _jaccard_similarity(page_shingles[pa.id], page_shingles[pb.id])
            simh = _simhash_similarity(pa.simhash, pb.simhash)
            combined = round(max(jaccard, (jaccard * 0.7 + simh * 0.3)), 2)

            if combined >= 25.0 or shared_count >= 2:
                if combined >= 75.0:
                    sev = 'high'
                    action = 'High content overlap. Differentiate page copy or use rel="canonical" if intentional.'
                elif combined >= 45.0:
                    sev = 'medium'
                    action = 'Moderate overlap detected. Review shared sections and clarify distinct page value.'
                else:
                    sev = 'low'
                    action = 'Minor overlapping paragraphs detected; verify if shared boilerplate is expected.'

                findings.append(
                    DuplicateContentFinding(
                        content_analysis=analysis,
                        page_a=pa.tracked_path,
                        page_b=pb.tracked_path,
                        matching_text=sample_match or f'{shared_count} matching paragraph(s); shingle overlap {jaccard}%.',
                        matching_paragraphs_count=shared_count,
                        similarity_percentage=combined,
                        detection_method='shingling_jaccard' if jaccard >= simh else 'simhash',
                        severity=sev,
                        suggested_action=action,
                    )
                )

    if findings:
        DuplicateContentFinding.objects.bulk_create(findings)
    return findings
