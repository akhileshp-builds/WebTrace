import json
from typing import Any, Dict

from django.conf import settings
from snapshots.models import Snapshot


def generate_gemini_change_report(
    snapshot_a: Snapshot,
    snapshot_b: Snapshot,
    diff_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate a grounded website evolution report using Gemini API from the Django backend.
    Never invents details or makes unsupported claims.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        return {
            'status': 'unconfigured',
            'data_sufficiency': 'partial',
            'executive_summary': (
                'Gemini AI analysis is not enabled because GEMINI_API_KEY is not configured on the server. '
                'Deterministic textual and structural diff metrics are still available.'
            ),
            'detected_changes': [],
            'design_changes': [],
            'content_changes': diff_result.get('confirmed_textual_changes', {}).get('added_lines', [])[:8],
            'navigation_changes': [],
            'added_sections': [],
            'removed_sections': [],
            'pricing_changes': [],
            'seo_metadata_changes': [],
            'important_observations': diff_result.get('verification_notes', []),
        }

    meta_a = snapshot_a.page_metadata or {}
    meta_b = snapshot_b.page_metadata or {}

    payload = {
        'website': snapshot_a.website.normalized_domain,
        'page_path': snapshot_a.tracked_path.path,
        'before': {
            'provider': snapshot_a.provider,
            'captured_at': snapshot_a.captured_at.isoformat(),
            'title': meta_a.get('title', ''),
            'meta_description': meta_a.get('meta_description', ''),
            'headings': meta_a.get('headings', [])[:20],
            'nav_links': meta_a.get('nav_links', [])[:20],
            'dom_summary': meta_a.get('dom_summary', {}),
            'text_excerpt': (snapshot_a.extracted_text or '')[:4500],
        },
        'after': {
            'provider': snapshot_b.provider,
            'captured_at': snapshot_b.captured_at.isoformat(),
            'title': meta_b.get('title', ''),
            'meta_description': meta_b.get('meta_description', ''),
            'headings': meta_b.get('headings', [])[:20],
            'nav_links': meta_b.get('nav_links', [])[:20],
            'dom_summary': meta_b.get('dom_summary', {}),
            'text_excerpt': (snapshot_b.extracted_text or '')[:4500],
        },
        'deterministic_diff': diff_result,
    }

    prompt = (
        "You are WebTrace's senior web-evolution analyst. Analyze ONLY the provided before/after snapshot data "
        "and deterministic diff. Do NOT invent, guess, or extrapolate details that are not present in the data. "
        "If the extracted text or metadata is missing or insufficient for a section, explicitly state 'Insufficient data'.\n\n"
        "Return valid JSON with exact keys:\n"
        "{\n"
        '  "data_sufficiency": "sufficient" | "partial" | "insufficient",\n'
        '  "executive_summary": "concise grounded summary",\n'
        '  "detected_changes": ["bullet 1 with evidence", ...],\n'
        '  "design_changes": ["..."],\n'
        '  "content_changes": ["..."],\n'
        '  "navigation_changes": ["..."],\n'
        '  "added_sections": ["..."],\n'
        '  "removed_sections": ["..."],\n'
        '  "pricing_changes": ["..."],\n'
        '  "seo_metadata_changes": ["..."],\n'
        '  "important_observations": ["..."]\n'
        "}\n\n"
        f"DATA:\n{json.dumps(payload, default=str)}"
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                temperature=0.2,
            ),
        )
        parsed = json.loads(response.text)
        parsed['status'] = 'ok'
        parsed['model'] = model_name
        return parsed
    except Exception as exc:
        return {
            'status': 'error',
            'data_sufficiency': 'partial',
            'executive_summary': 'Change analysis is temporarily unavailable. Your snapshots and diff metrics are still saved.',
            'error_detail': str(exc)[:200],
            'detected_changes': [],
            'design_changes': [],
            'content_changes': [],
            'navigation_changes': [],
            'added_sections': [],
            'removed_sections': [],
            'pricing_changes': [],
            'seo_metadata_changes': [],
            'important_observations': diff_result.get('verification_notes', []),
        }
