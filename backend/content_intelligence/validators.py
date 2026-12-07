from typing import List, Tuple
from rest_framework.exceptions import ValidationError
from security.url_security_service import URLSecurityError, normalize_user_url


def validate_analysis_request(data: dict) -> Tuple[str, str, int, bool]:
    """Validate incoming ContentAnalysis creation parameters."""
    analysis_type = data.get('analysis_type', 'full_site')
    if analysis_type not in ('full_site', 'selected_pages', 'single_page'):
        raise ValidationError({'analysis_type': 'Must be full_site, selected_pages, or single_page.'})

    raw_url = (data.get('url') or '').strip()
    website_id = data.get('website_id')
    if not website_id and not raw_url:
        raise ValidationError({'detail': 'Provide either website_id or url.'})

    if raw_url:
        try:
            normalize_user_url(raw_url, resolve_dns=True)
        except URLSecurityError as exc:
            raise ValidationError({'url': str(exc)})

    try:
        max_pages = int(data.get('max_pages', 15))
    except (TypeError, ValueError):
        max_pages = 15
    max_pages = max(1, min(max_pages, 30))

    run_plagiarism = bool(data.get('run_plagiarism', True))
    return analysis_type, raw_url, max_pages, run_plagiarism


def validate_page_ids(raw_ids) -> List[int]:
    if not raw_ids:
        return []
    if not isinstance(raw_ids, list):
        raise ValidationError({'page_ids': 'page_ids must be a list of integers.'})
    cleaned = []
    for item in raw_ids[:30]:
        try:
            cleaned.append(int(item))
        except (TypeError, ValueError):
            continue
    return cleaned
