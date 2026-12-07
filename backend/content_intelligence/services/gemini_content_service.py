import json
from django.conf import settings
from content_intelligence.models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentQualityFinding,
    DuplicateContentFinding,
    KeywordFinding,
    PlagiarismFinding,
)


def generate_gemini_content_recommendations(analysis: ContentAnalysis) -> dict:
    """
    Generate grounded Gemini AI content recommendations strictly from persisted
    ContentAnalysis findings. Never invents URLs, plagiarism sources, or keyword volumes.
    """
    dups = list(DuplicateContentFinding.objects.filter(content_analysis=analysis).values(
        'page_a__path', 'page_b__path', 'similarity_percentage', 'detection_method', 'severity'
    )[:12])
    kws = list(KeywordFinding.objects.filter(content_analysis=analysis).values(
        'tracked_path__path', 'keyword', 'frequency', 'density', 'placements', 'is_stuffed'
    )[:20])
    cann = list(CannibalizationFinding.objects.filter(content_analysis=analysis).values(
        'keyword', 'overlap_percentage', 'recommendation'
    )[:10])
    qual = list(ContentQualityFinding.objects.filter(content_analysis=analysis).values(
        'tracked_path__path', 'issue_type', 'category', 'description', 'severity'
    )[:20])
    plag = list(PlagiarismFinding.objects.filter(content_analysis=analysis).values(
        'original_page__path', 'source_url', 'match_type', 'similarity_percentage', 'verification_status'
    )[:10])

    evidence = {
        'website': analysis.website.normalized_domain,
        'analyzed_pages': analysis.analyzed_pages,
        'summary_metrics': analysis.summary_metrics,
        'duplicates': dups,
        'keywords': kws,
        'cannibalization': cann,
        'quality_issues': qual,
        'plagiarism_checks': plag,
    }

    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        fallback_recs = [
            {
                'problem_identified': q['description'],
                'supporting_evidence': f"Page {q['tracked_path__path']} ({q['issue_type']})",
                'why_it_matters': 'Impacts content clarity, structure, or search relevance.',
                'suggested_improvement': 'Address the flagged structure or metadata gap.',
                'priority': q['severity'].title(),
            }
            for q in qual[:6]
        ]
        return {
            'status': 'unconfigured',
            'summary': 'GEMINI_API_KEY is not configured. Showing algorithmic findings only.',
            'verified_findings': [
                f"Analyzed {analysis.analyzed_pages} page(s) on {analysis.website.normalized_domain}.",
                f"Detected {len(dups)} duplicate/thin-content finding(s) and {len(qual)} quality issue(s).",
            ],
            'algorithmic_estimates': [
                f"Keyword stuffing flags: {sum(1 for k in kws if k['is_stuffed'])}",
                f"Cannibalization candidates: {len(cann)}",
            ],
            'recommendations': fallback_recs,
            'unavailable_information': ['Gemini AI natural-language synthesis (GEMINI_API_KEY not set)'],
        }

    prompt = (
        "You are WebTrace's Content Intelligence & SEO Strategist. Base your analysis ONLY on the provided JSON. "
        "NEVER invent plagiarism sources, matching URLs, similarity percentages, keyword search volumes, or rankings. "
        "Return valid JSON with exact keys:\n"
        "{\n"
        '  "summary": "executive content analysis summary",\n'
        '  "verified_findings": ["..."],\n'
        '  "algorithmic_estimates": ["..."],\n'
        '  "unavailable_information": ["..."],\n'
        '  "duplicate_explanation": "...",\n'
        '  "cannibalization_explanation": "...",\n'
        '  "recommendations": [\n'
        '    {"problem_identified": "...", "supporting_evidence": "...", "why_it_matters": "...", "suggested_improvement": "...", "priority": "High|Medium|Low"}\n'
        '  ]\n'
        "}\n\n"
        f"DATA:\n{json.dumps(evidence, default=str)}"
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type='application/json', temperature=0.2),
        )
        parsed = json.loads(resp.text)
        parsed['status'] = 'ok'
        parsed['model'] = model_name
        analysis.ai_recommendations = parsed
        analysis.save(update_fields=['ai_recommendations'])
        return parsed
    except Exception as exc:
        return {
            'status': 'error',
            'summary': 'Gemini recommendation generation temporarily unavailable.',
            'error_detail': str(exc)[:180],
            'verified_findings': [],
            'recommendations': [],
        }
