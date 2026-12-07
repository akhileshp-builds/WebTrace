import re
from typing import List

from content_intelligence.models import (
    ContentAnalysis,
    ContentQualityFinding,
    ExtractedPageContent,
)


def _compute_readability(text: str, paragraphs: list) -> dict:
    sentences = [s.strip() for s in re.split(r'[.!?]+', text or '') if len(s.strip().split()) >= 2]
    words = (text or '').split()
    avg_sentence_len = round(len(words) / max(len(sentences), 1), 1)
    avg_para_len = round(len(words) / max(len(paragraphs or []), 1), 1)
    complex_sentences = sum(1 for s in sentences if len(s.split()) > 25)
    passive_hits = len(re.findall(r'\b(was|were|is|are|been|being)\s+[a-z]+ed\b', (text or '').lower()))
    passive_ratio = round((passive_hits / max(len(sentences), 1)) * 100.0, 1)

    readability_level = (
        'Easy to Read' if avg_sentence_len <= 16
        else 'Moderate' if avg_sentence_len <= 24
        else 'Complex / Dense'
    )
    return {
        'sentence_count': len(sentences),
        'avg_sentence_length': avg_sentence_len,
        'avg_paragraph_length': avg_para_len,
        'complex_sentences': complex_sentences,
        'passive_voice_ratio': passive_ratio,
        'readability_indicator': readability_level,
    }


def run_content_quality_audit(analysis: ContentAnalysis) -> List[ContentQualityFinding]:
    """Audit structure, length, readability, SEO optimization, and trust signals."""
    pages = list(
        ExtractedPageContent.objects.filter(
            content_analysis=analysis, extraction_status__in=('success', 'partial')
        ).select_related('tracked_path')
    )
    findings: List[ContentQualityFinding] = []

    for page in pages:
        headings = page.headings or {}
        h1_list = headings.get('h1') or []
        h2_list = headings.get('h2') or []
        readability = _compute_readability(page.extracted_text, page.paragraphs)
        page_issues = 0

        def _add(issue_type: str, category: str, desc: str, severity: str, rec: str):
            nonlocal page_issues
            page_issues += 1
            findings.append(
                ContentQualityFinding(
                    content_analysis=analysis,
                    tracked_path=page.tracked_path,
                    issue_type=issue_type,
                    category=category,
                    description=desc,
                    severity=severity,
                    recommendation=rec,
                )
            )

        # Structure
        if len(h1_list) == 0:
            _add('missing_h1', 'structure', 'Page is missing an <h1> heading.', 'high', 'Add one descriptive <h1> heading reflecting the primary topic.')
        elif len(h1_list) > 1:
            _add('multiple_h1', 'structure', f'Page contains {len(h1_list)} <h1> headings.', 'medium', 'Consolidate to a single primary <h1> heading.')
        if len(h2_list) == 0 and page.word_count >= 250:
            _add('missing_h2', 'structure', 'No <h2> subheadings found in long-form content.', 'medium', 'Break content into scannable <h2> sections.')

        # Length
        if page.word_count < 150:
            _add('thin_content', 'length', f'Thin content detected ({page.word_count} words).', 'high' if page.word_count < 60 else 'medium', 'Expand with original, helpful details or merge with a related page.')

        # Readability
        if readability['avg_sentence_length'] > 25:
            _add('long_sentences', 'readability', f"Average sentence length is {readability['avg_sentence_length']} words.", 'low', 'Split long sentences to improve scannability.')
        if readability['passive_voice_ratio'] > 30.0:
            _add('excessive_passive_voice', 'readability', f"Passive voice detected in ~{readability['passive_voice_ratio']}% of sentences.", 'low', 'Prefer active voice for clearer, more direct messaging.')

        # Optimization
        if len(page.page_title.strip()) < 15:
            _add('weak_title', 'optimization', 'Page title is missing or too short (< 15 chars).', 'high', 'Write a clear, keyword-relevant title (30–65 characters).')
        if not page.meta_description.strip():
            _add('missing_meta_description', 'optimization', 'Meta description is missing.', 'medium', 'Add a concise 120–155 character meta description.')
        if page.internal_links_count == 0:
            _add('no_internal_links', 'optimization', 'No internal links detected on this page.', 'medium', 'Link to relevant internal pages to strengthen site architecture.')
        if page.images_missing_alt > 0:
            _add('missing_image_alt', 'optimization', f'{page.images_missing_alt} image(s) missing alt attributes.', 'medium', 'Add descriptive alt text to informative images.')
        if not page.structured_data:
            _add('missing_structured_data', 'optimization', 'No JSON-LD structured data detected.', 'low', 'Add relevant schema.org JSON-LD markup.')

        # Trust signals
        if not page.published_at and not page.modified_at:
            _add('missing_dates', 'trust', 'No publication or modification date metadata found.', 'low', 'Include clear published/updated dates where appropriate for freshness.')

        score = max(15, 100 - (page_issues * 9))
        page.readability_metrics = readability
        page.quality_score = score
        page.save(update_fields=['readability_metrics', 'quality_score'])

    if findings:
        ContentQualityFinding.objects.bulk_create(findings)
    return findings
