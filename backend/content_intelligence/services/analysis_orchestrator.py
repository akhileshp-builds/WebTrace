from typing import List
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from django.utils import timezone

from content_intelligence.models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentQualityFinding,
    DuplicateContentFinding,
    ExtractedPageContent,
    KeywordFinding,
    PlagiarismFinding,
)
from content_intelligence.services.duplicate_service import run_internal_duplicate_detection
from content_intelligence.services.evolution_service import sync_content_evolution_for_path
from content_intelligence.services.extraction_service import extract_page_for_analysis
from content_intelligence.services.keyword_service import run_keyword_and_cannibalization_analysis
from content_intelligence.services.plagiarism_service import run_external_plagiarism_check
from content_intelligence.services.quality_service import run_content_quality_audit
from security.url_security_service import safe_http_get
from websites.models import TrackedPath
from websites.services import discover_inner_pages


def _load_robots_parser(origin: str) -> RobotFileParser:
    rp = RobotFileParser()
    try:
        resp = safe_http_get(f'{origin}/robots.txt', timeout=5, max_bytes=128 * 1024)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
        else:
            rp.allow_all = True
    except Exception:
        rp.allow_all = True
    return rp


def execute_content_analysis(
    analysis_id: int,
    page_ids: List[int] | None = None,
    max_pages: int = 12,
    run_plagiarism: bool = True,
) -> ContentAnalysis:
    analysis = ContentAnalysis.objects.select_related('website').get(pk=analysis_id)
    website = analysis.website

    analysis.analysis_status = 'running'
    analysis.started_at = timezone.now()
    analysis.progress_message = 'Discovering website pages...'
    analysis.save(update_fields=['analysis_status', 'started_at', 'progress_message'])

    try:
        if analysis.analysis_type == 'full_site' and website.tracked_paths.count() <= 1:
            discover_inner_pages(website)

        if page_ids:
            target_paths = list(TrackedPath.objects.filter(website=website, id__in=page_ids)[:max_pages])
        else:
            target_paths = list(TrackedPath.objects.filter(website=website).order_by('-is_homepage', 'path')[:max_pages])

        if not target_paths:
            hp, _ = TrackedPath.objects.get_or_create(
                website=website,
                path='/',
                defaults={'normalized_url': website.original_url, 'is_homepage': True},
            )
            target_paths = [hp]

        analysis.total_pages = len(target_paths)
        analysis.save(update_fields=['total_pages'])

        parsed_origin = urlparse(website.original_url)
        rp = _load_robots_parser(f'{parsed_origin.scheme}://{parsed_origin.netloc}')

        for idx, tp in enumerate(target_paths, start=1):
            analysis.progress_message = f'Extracting content ({idx}/{len(target_paths)}): {tp.path}'
            analysis.save(update_fields=['progress_message'])
            extract_page_for_analysis(analysis, tp, rp)
            analysis.analyzed_pages = idx
            analysis.save(update_fields=['analyzed_pages'])

        analysis.progress_message = 'Running duplicate content detection...'
        analysis.save(update_fields=['progress_message'])
        dups = run_internal_duplicate_detection(analysis)

        analysis.progress_message = 'Analyzing keywords & cannibalization...'
        analysis.save(update_fields=['progress_message'])
        kw_stats = run_keyword_and_cannibalization_analysis(analysis)

        analysis.progress_message = 'Running content quality audit...'
        analysis.save(update_fields=['progress_message'])
        qual = run_content_quality_audit(analysis)

        plag = []
        if run_plagiarism:
            analysis.progress_message = 'Checking external similarity provider...'
            analysis.save(update_fields=['progress_message'])
            plag = run_external_plagiarism_check(analysis)

        for tp in target_paths:
            sync_content_evolution_for_path(tp)

        extracted_qs = ExtractedPageContent.objects.filter(content_analysis=analysis)
        scores = [p.quality_score for p in extracted_qs if p.quality_score is not None]
        avg_quality = round(sum(scores) / len(scores)) if scores else None
        dup_pages = len({d.page_a_id for d in dups if d.detection_method != 'thin_content'})
        exact_para_dups = sum(d.matching_paragraphs_count for d in dups)
        thin_pages = sum(1 for d in dups if d.detection_method == 'thin_content')
        ext_matches = sum(1 for p in plag if p.match_type in ('Exact Match', 'High Similarity', 'Possible Match'))

        analysis.summary_metrics = {
            'total_pages_analyzed': extracted_qs.count(),
            'pages_with_duplicates': dup_pages,
            'exact_duplicate_paragraphs': exact_para_dups,
            'potential_external_matches': ext_matches,
            'keywords_discovered': kw_stats['keywords_count'],
            'cannibalization_candidates': kw_stats['cannibalization_count'],
            'thin_content_pages': thin_pages,
            'quality_issues_count': len(qual),
            'average_quality_score': avg_quality,
        }
        analysis.analysis_status = 'completed'
        analysis.completed_at = timezone.now()
        analysis.progress_message = 'Analysis complete.'
        analysis.save()
    except Exception as exc:
        analysis.analysis_status = 'failed'
        analysis.progress_message = f'Analysis failed: {str(exc)[:200]}'
        analysis.completed_at = timezone.now()
        analysis.save()

    return analysis
