from typing import Any, Dict, List
from bs4 import BeautifulSoup

from security.url_security_service import safe_http_get
from websites.models import TrackedPath, Website
from .models import AccessibilityReport


def analyze_accessibility(website: Website, tracked_path: TrackedPath | None, url: str) -> AccessibilityReport:
    """Analyze DOM accessibility indicators with WCAG references (never claims full WCAG compliance alone)."""
    resp = safe_http_get(url, timeout=14)
    soup = BeautifulSoup(resp.text, 'lxml')

    html_tag = soup.find('html')
    has_lang = bool(html_tag and (html_tag.get('lang') or '').strip())

    imgs = soup.find_all('img')
    imgs_missing_alt = sum(1 for im in imgs if not (im.get('alt') or '').strip())

    buttons = soup.find_all('button')
    unnamed_buttons = sum(
        1 for b in buttons
        if not (b.get_text(strip=True) or b.get('aria-label') or b.get('aria-labelledby') or b.get('title'))
    )

    links = soup.find_all('a', href=True)
    unnamed_links = sum(
        1 for a in links
        if not (a.get_text(strip=True) or a.get('aria-label') or a.get('title') or a.find('img', alt=True))
    )

    inputs = [i for i in soup.find_all(['input', 'select', 'textarea']) if i.get('type') not in ('hidden', 'submit', 'button')]
    label_fors = {lb.get('for') for lb in soup.find_all('label') if lb.get('for')}
    unlabeled_inputs = sum(
        1 for inp in inputs
        if not (
            (inp.get('id') and inp.get('id') in label_fors)
            or inp.get('aria-label')
            or inp.get('aria-labelledby')
            or inp.find_parent('label')
        )
    )

    has_main = bool(soup.find('main') or soup.find(attrs={'role': 'main'}))
    has_nav = bool(soup.find('nav') or soup.find(attrs={'role': 'navigation'}))
    has_header = bool(soup.find('header') or soup.find(attrs={'role': 'banner'}))
    has_footer = bool(soup.find('footer') or soup.find(attrs={'role': 'contentinfo'}))

    aria_count = sum(1 for el in soup.find_all(True) if any(k.startswith('aria-') for k in el.attrs))
    h1_count = len(soup.find_all('h1'))

    checks: List[Dict[str, Any]] = [
        {
            'id': 'html-lang',
            'title': 'Document Language Attribute',
            'wcag': 'WCAG 3.1.1 (Level A)',
            'status': 'passed' if has_lang else 'failed',
            'detail': f'lang="{html_tag.get("lang")}"' if has_lang else 'Missing lang attribute on <html>.',
            'fix': 'Add lang="en" (or appropriate BCP 47 tag) to the <html> element.',
        },
        {
            'id': 'img-alt',
            'title': 'Images Have Alternative Text',
            'wcag': 'WCAG 1.1.1 (Level A)',
            'status': 'passed' if imgs_missing_alt == 0 else 'warning',
            'detail': f'{imgs_missing_alt} of {len(imgs)} images missing alt text.',
            'fix': 'Provide descriptive alt text for informative images or alt="" for decorative ones.',
        },
        {
            'id': 'button-name',
            'title': 'Buttons Have Accessible Names',
            'wcag': 'WCAG 4.1.2 (Level A)',
            'status': 'passed' if unnamed_buttons == 0 else 'failed',
            'detail': f'{unnamed_buttons} of {len(buttons)} buttons lack accessible text/aria-label.',
            'fix': 'Ensure every <button> has visible text or an aria-label attribute.',
        },
        {
            'id': 'link-name',
            'title': 'Links Have Discernible Text',
            'wcag': 'WCAG 2.4.4 (Level A)',
            'status': 'passed' if unnamed_links == 0 else 'warning',
            'detail': f'{unnamed_links} of {len(links)} links lack discernible text.',
            'fix': 'Add descriptive link text or aria-label for icon-only links.',
        },
        {
            'id': 'form-labels',
            'title': 'Form Controls Have Labels',
            'wcag': 'WCAG 1.3.1 / 3.3.2 (Level A)',
            'status': 'passed' if unlabeled_inputs == 0 else 'failed',
            'detail': f'{unlabeled_inputs} of {len(inputs)} form inputs lack associated labels.',
            'fix': 'Associate <label for="..."> or aria-label with every input control.',
        },
        {
            'id': 'landmarks',
            'title': 'Semantic Landmark Elements',
            'wcag': 'WCAG 1.3.1 (Level A)',
            'status': 'passed' if (has_main and has_nav) else 'warning',
            'detail': f'header={has_header}, nav={has_nav}, main={has_main}, footer={has_footer}',
            'fix': 'Use <header>, <nav>, <main>, and <footer> semantic landmarks.',
        },
        {
            'id': 'heading-hierarchy',
            'title': 'Primary Heading Structure',
            'wcag': 'WCAG 1.3.1 / 2.4.6',
            'status': 'passed' if h1_count >= 1 else 'warning',
            'detail': f'{h1_count} <h1> element(s) detected.',
            'fix': 'Include a primary <h1> heading and maintain logical heading nesting.',
        },
    ]

    passed_n = sum(1 for c in checks if c['status'] == 'passed')
    score = round((passed_n / len(checks)) * 100)

    return AccessibilityReport.objects.create(
        website=website,
        tracked_path=tracked_path,
        url=resp.url,
        score=score,
        audit_results={
            'checks': checks,
            'passed_count': passed_n,
            'failed_count': sum(1 for c in checks if c['status'] == 'failed'),
            'warning_count': sum(1 for c in checks if c['status'] == 'warning'),
            'aria_elements_count': aria_count,
            'disclaimer': 'Automated DOM accessibility check only; manual keyboard and screen-reader testing is required for full WCAG compliance.',
        },
    )
