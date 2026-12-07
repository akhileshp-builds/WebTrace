import re
from collections import Counter, defaultdict
from typing import Dict, List, Set

from content_intelligence.models import (
    CannibalizationFinding,
    ContentAnalysis,
    ExtractedPageContent,
    KeywordFinding,
)

STOPWORDS: Set[str] = {
    'the', 'and', 'for', 'that', 'with', 'this', 'from', 'are', 'was', 'were', 'been', 'have',
    'has', 'had', 'not', 'but', 'you', 'your', 'our', 'their', 'they', 'them', 'will', 'would',
    'can', 'could', 'should', 'into', 'about', 'more', 'all', 'any', 'how', 'what', 'when',
    'where', 'which', 'who', 'why', 'also', 'than', 'then', 'only', 'other', 'some', 'such',
    'very', 'just', 'over', 'most', 'each', 'make', 'like', 'use', 'used', 'using', 'get',
    'its', 'out', 'new', 'one', 'two', 'may', 'see', 'well', 'way', 'page', 'website', 'home',
}


def _tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r'[a-z][a-z0-9\-]{2,}', (text or '').lower()) if t not in STOPWORDS]


def _extract_ngrams(tokens: List[str], n: int) -> List[str]:
    if len(tokens) < n:
        return []
    return [' '.join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def run_keyword_and_cannibalization_analysis(analysis: ContentAnalysis) -> Dict[str, int]:
    """
    Calculate keyword frequency, density, placements, stuffing, and cross-page
    keyword cannibalization strictly from actual extracted content.
    """
    pages = list(
        ExtractedPageContent.objects.filter(
            content_analysis=analysis, extraction_status__in=('success', 'partial')
        ).select_related('tracked_path')
    )

    kw_records: List[KeywordFinding] = []
    # Map keyword -> list of (page_url, frequency, placements)
    kw_page_map: Dict[str, List[dict]] = defaultdict(list)

    for page in pages:
        tokens = _tokenize(page.extracted_text)
        total_words = max(page.word_count, len(tokens), 1)
        if not tokens:
            continue

        unigrams = Counter(tokens)
        bigrams = Counter(_extract_ngrams(tokens, 2))
        trigrams = Counter(_extract_ngrams(tokens, 3))

        title_l = (page.page_title or '').lower()
        desc_l = (page.meta_description or '').lower()
        slug_l = (page.tracked_path.path or '').lower()
        h1_l = ' '.join((page.headings or {}).get('h1', [])).lower()
        h2_l = ' '.join((page.headings or {}).get('h2', [])).lower()
        h3_l = ' '.join((page.headings or {}).get('h3', [])).lower()
        first_para_l = (page.paragraphs[0] if page.paragraphs else '').lower()

        candidates = []
        for kw, freq in unigrams.most_common(8):
            candidates.append((kw, freq, 'primary' if len(candidates) < 2 else 'secondary'))
        for kw, freq in bigrams.most_common(6):
            if freq >= 2:
                candidates.append((kw, freq, 'secondary'))
        for kw, freq in trigrams.most_common(4):
            if freq >= 2:
                candidates.append((kw, freq, 'long_tail'))

        seen_kw = set()
        for kw, freq, kw_type in candidates:
            if kw in seen_kw:
                continue
            seen_kw.add(kw)

            density = round((freq / total_words) * 100.0, 2)
            placements = []
            if kw in title_l:
                placements.append('Title')
            if kw in desc_l:
                placements.append('Meta Description')
            if kw.replace(' ', '-') in slug_l or kw in slug_l:
                placements.append('URL Slug')
            if kw in h1_l:
                placements.append('H1')
            if kw in h2_l:
                placements.append('H2')
            if kw in h3_l:
                placements.append('H3')
            if kw in first_para_l:
                placements.append('First Paragraph')
            placements.append('Main Content')

            is_stuffed = density > 3.5 and freq >= 4
            priority = 'High' if ('Title' in placements or 'H1' in placements or kw_type == 'primary') else 'Medium'

            kw_records.append(
                KeywordFinding(
                    content_analysis=analysis,
                    tracked_path=page.tracked_path,
                    keyword=kw,
                    frequency=freq,
                    density=density,
                    placements=placements,
                    keyword_type=kw_type,
                    priority=priority,
                    is_stuffed=is_stuffed,
                )
            )

            if freq >= 2 and ('Title' in placements or 'H1' in placements or kw_type == 'primary'):
                kw_page_map[kw].append({
                    'page_id': page.tracked_path.id,
                    'url': page.tracked_path.normalized_url,
                    'path': page.tracked_path.path,
                    'frequency': freq,
                    'placements': placements,
                })

    if kw_records:
        KeywordFinding.objects.bulk_create(kw_records)

    # Keyword Cannibalization Detection
    cann_records: List[CannibalizationFinding] = []
    for kw, competing in kw_page_map.items():
        if len(competing) >= 2:
            overlap_pct = round(min(100.0, (len(competing) / max(len(pages), 2)) * 100.0), 1)
            cann_records.append(
                CannibalizationFinding(
                    content_analysis=analysis,
                    keyword=kw,
                    competing_pages=competing[:10],
                    overlap_percentage=overlap_pct,
                    topic_similarity=overlap_pct,
                    recommendation=(
                        f'Multiple pages target "{kw}". Differentiate search intent, rework titles/H1s, '
                        'or strengthen internal linking to designate a primary page.'
                    ),
                )
            )

    if cann_records:
        CannibalizationFinding.objects.bulk_create(cann_records[:40])

    return {
        'keywords_count': len(kw_records),
        'cannibalization_count': len(cann_records[:40]),
    }
