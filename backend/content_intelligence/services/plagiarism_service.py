import difflib
import re
from typing import Dict, List
from urllib.parse import urlparse

import requests
from django.conf import settings

from content_intelligence.models import (
    ContentAnalysis,
    ExtractedPageContent,
    PlagiarismFinding,
)
from content_intelligence.services.extraction_service import extract_main_content_from_html
from security.url_security_service import safe_http_get


class BasePlagiarismProvider:
    name = 'none'

    def is_configured(self) -> bool:
        return False

    def search_phrase(self, phrase: str) -> List[Dict[str, str]]:
        return []


class GoogleCustomSearchProvider(BasePlagiarismProvider):
    name = 'google_cse'

    def __init__(self):
        self.api_key = getattr(settings, 'GOOGLE_CSE_API_KEY', '').strip()
        self.cx = getattr(settings, 'GOOGLE_CSE_CX', '').strip()

    def is_configured(self) -> bool:
        return bool(self.api_key and self.cx)

    def search_phrase(self, phrase: str) -> List[Dict[str, str]]:
        resp = requests.get(
            'https://www.googleapis.com/customsearch/v1',
            params={'key': self.api_key, 'cx': self.cx, 'q': f'"{phrase}"', 'num': 5},
            timeout=10,
        )
        resp.raise_for_status()
        items = resp.json().get('items') or []
        return [
            {'url': it.get('link', ''), 'snippet': it.get('snippet', '')}
            for it in items if it.get('link')
        ]


class BingWebSearchProvider(BasePlagiarismProvider):
    name = 'bing_search'

    def __init__(self):
        self.api_key = getattr(settings, 'BING_SEARCH_API_KEY', '').strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def search_phrase(self, phrase: str) -> List[Dict[str, str]]:
        resp = requests.get(
            'https://api.bing.microsoft.com/v7.0/search',
            headers={'Ocp-Apim-Subscription-Key': self.api_key},
            params={'q': f'"{phrase}"', 'count': 5},
            timeout=10,
        )
        resp.raise_for_status()
        values = (resp.json().get('webPages') or {}).get('value') or []
        return [
            {'url': it.get('url', ''), 'snippet': it.get('snippet', '')}
            for it in values if it.get('url')
        ]


def get_plagiarism_provider() -> BasePlagiarismProvider:
    pref = getattr(settings, 'PLAGIARISM_PROVIDER', 'none').strip().lower()
    if pref == 'google_cse':
        p = GoogleCustomSearchProvider()
        if p.is_configured():
            return p
    elif pref == 'bing':
        p = BingWebSearchProvider()
        if p.is_configured():
            return p

    # Auto-detect if keys are set
    g = GoogleCustomSearchProvider()
    if g.is_configured():
        return g
    b = BingWebSearchProvider()
    if b.is_configured():
        return b
    return BasePlagiarismProvider()


def _select_search_passages(paragraphs: List[str], max_passages: int = 3) -> List[str]:
    passages = []
    for p in paragraphs or []:
        words = re.sub(r'\s+', ' ', p).strip().split()
        if len(words) >= 12:
            passages.append(' '.join(words[:16]))
        if len(passages) >= max_passages:
            break
    return passages


def run_external_plagiarism_check(analysis: ContentAnalysis) -> List[PlagiarismFinding]:
    """
    Query a configured external search provider for passage similarity and verify
    publicly accessible candidate pages. Never fabricates matches if unconfigured.
    """
    provider = get_plagiarism_provider()
    pages = list(
        ExtractedPageContent.objects.filter(
            content_analysis=analysis, extraction_status__in=('success', 'partial')
        ).select_related('tracked_path')[:10]
    )

    if not provider.is_configured():
        findings = [
            PlagiarismFinding(
                content_analysis=analysis,
                original_page=page.tracked_path,
                source_url='',
                matched_text='',
                similarity_percentage=0.0,
                match_type='Unable to Verify',
                provider='none',
                verification_status=(
                    'External plagiarism search provider is not configured. '
                    'Set PLAGIARISM_PROVIDER (google_cse or bing) and API credentials in backend/.env.'
                ),
            )
            for page in pages[:3]
        ]
        if findings:
            PlagiarismFinding.objects.bulk_create(findings)
        return findings

    findings: List[PlagiarismFinding] = []
    target_domain = analysis.website.normalized_domain

    for page in pages:
        passages = _select_search_passages(page.paragraphs, max_passages=2)
        if not passages:
            continue

        page_matched = False
        for passage in passages:
            try:
                candidates = provider.search_phrase(passage)
            except Exception as exc:
                findings.append(
                    PlagiarismFinding(
                        content_analysis=analysis,
                        original_page=page.tracked_path,
                        matched_text=passage,
                        match_type='Unable to Verify',
                        provider=provider.name,
                        verification_status=f'Provider query failed: {str(exc)[:120]}',
                    )
                )
                continue

            for cand in candidates:
                cand_url = cand.get('url', '')
                cand_host = (urlparse(cand_url).hostname or '').lower().lstrip('www.')
                if not cand_url or cand_host == target_domain:
                    continue

                sim_pct = 0.0
                ver_status = 'Snippet match only'
                try:
                    c_resp = safe_http_get(cand_url, timeout=8, max_bytes=1024 * 1024)
                    if c_resp.status_code == 200:
                        c_extracted = extract_main_content_from_html(c_resp.text, cand_url)
                        c_text = c_extracted['extracted_text'].lower()
                        if passage.lower() in c_text:
                            sim_pct = 100.0
                            ver_status = 'Verified exact passage in fetched candidate page'
                        else:
                            sim_pct = round(
                                difflib.SequenceMatcher(None, passage.lower(), c_text[:4000]).ratio() * 100.0,
                                1,
                            )
                            ver_status = 'Verified candidate page fetched'
                except Exception:
                    sim_pct = round(
                        difflib.SequenceMatcher(None, passage.lower(), (cand.get('snippet') or '').lower()).ratio() * 100.0,
                        1,
                    )
                    ver_status = 'Candidate URL inaccessible; snippet comparison only'

                if sim_pct >= 90.0:
                    m_type = 'Exact Match'
                elif sim_pct >= 65.0:
                    m_type = 'High Similarity'
                elif sim_pct >= 35.0:
                    m_type = 'Possible Match'
                else:
                    continue

                page_matched = True
                findings.append(
                    PlagiarismFinding(
                        content_analysis=analysis,
                        original_page=page.tracked_path,
                        source_url=cand_url[:2048],
                        matched_text=passage,
                        similarity_percentage=sim_pct,
                        match_type=m_type,
                        provider=provider.name,
                        verification_status=ver_status,
                    )
                )

        if not page_matched:
            findings.append(
                PlagiarismFinding(
                    content_analysis=analysis,
                    original_page=page.tracked_path,
                    matched_text=passages[0],
                    similarity_percentage=0.0,
                    match_type='No Match Found',
                    provider=provider.name,
                    verification_status='No matching external URLs returned by search provider (limited to provider index coverage).',
                )
            )

    if findings:
        PlagiarismFinding.objects.bulk_create(findings)
    return findings
