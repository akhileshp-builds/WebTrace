from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List
from urllib.parse import urlparse

import requests
from django.conf import settings

from security.url_security_service import URLSecurityError, validate_url_safety
from websites.models import TrackedPath, Website
from .models import PerformanceReport

PAGESPEED_ENDPOINT = 'https://www.googleapis.com/pagespeedonline/v5/runPagespeed'
CRUX_ENDPOINT = 'https://chromeuxreport.googleapis.com/v1/records:queryRecord'


def _extract_psi_payload(raw: Dict[str, Any], strategy: str) -> Dict[str, Any]:
    lhr = raw.get('lighthouseResult') or {}
    cats = lhr.get('categories') or {}
    audits = lhr.get('audits') or {}

    def _score(cat_key):
        val = (cats.get(cat_key) or {}).get('score')
        return round(val * 100) if isinstance(val, (int, float)) else None

    def _metric(audit_key):
        a = audits.get(audit_key) or {}
        return {
            'id': audit_key,
            'title': a.get('title', audit_key),
            'display_value': a.get('displayValue'),
            'numeric_value': a.get('numericValue'),
            'score': a.get('score'),
        }

    metrics = {
        'fcp': _metric('first-contentful-paint'),
        'lcp': _metric('largest-contentful-paint'),
        'inp': _metric('interaction-to-next-paint'),
        'cls': _metric('cumulative-layout-shift'),
        'speed_index': _metric('speed-index'),
        'tbt': _metric('total-blocking-time'),
        'ttfb': _metric('server-response-time'),
        'tti': _metric('interactive'),
    }

    opportunities = []
    diagnostics = []
    passed_count = 0
    failed_count = 0
    info_count = 0

    for audit_id, audit in audits.items():
        score_mode = audit.get('scoreDisplayMode')
        score = audit.get('score')
        details = audit.get('details') or {}

        if score_mode in ('informative', 'notApplicable', 'manual'):
            info_count += 1
        elif score == 1:
            passed_count += 1
        elif isinstance(score, (int, float)) and score < 0.9:
            failed_count += 1

        if details.get('type') == 'opportunity' and isinstance(score, (int, float)) and score < 0.9:
            opportunities.append({
                'id': audit_id,
                'title': audit.get('title', ''),
                'description': audit.get('description', ''),
                'display_value': audit.get('displayValue', ''),
                'overall_savings_ms': details.get('overallSavingsMs'),
                'overall_savings_bytes': details.get('overallSavingsBytes'),
                'score': score,
            })
        elif details.get('type') in ('table', 'debugdata') and isinstance(score, (int, float)) and score < 0.9:
            diagnostics.append({
                'id': audit_id,
                'title': audit.get('title', ''),
                'display_value': audit.get('displayValue', ''),
                'score': score,
            })

    opportunities.sort(key=lambda o: o.get('overall_savings_ms') or 0, reverse=True)

    return {
        'available': True,
        'strategy': strategy,
        'source': 'Google PageSpeed Insights (Lighthouse Lab Data)',
        'scores': {
            'performance': _score('performance'),
            'accessibility': _score('accessibility'),
            'best_practices': _score('best-practices'),
            'seo': _score('seo'),
        },
        'metrics': metrics,
        'opportunities': opportunities[:15],
        'diagnostics': diagnostics[:12],
        'audit_counts': {
            'passed': passed_count,
            'failed': failed_count,
            'informational': info_count,
        },
    }


def run_pagespeed_audit(url: str, strategy: str = 'mobile') -> Dict[str, Any]:
    """Query Google PageSpeed Insights v5 API for mobile or desktop Lighthouse data."""
    params = [
        ('url', url),
        ('strategy', strategy),
        ('category', 'performance'),
        ('category', 'accessibility'),
        ('category', 'best-practices'),
        ('category', 'seo'),
    ]
    api_key = getattr(settings, 'PAGESPEED_API_KEY', '').strip()
    if api_key:
        params.append(('key', api_key))

    try:
        resp = requests.get(PAGESPEED_ENDPOINT, params=params, timeout=35)
        if resp.status_code != 200:
            err_msg = resp.json().get('error', {}).get('message') if resp.content else f'HTTP {resp.status_code}'
            return {
                'available': False,
                'strategy': strategy,
                'error': err_msg or f'PageSpeed API returned HTTP {resp.status_code}',
            }
        return _extract_psi_payload(resp.json(), strategy)
    except Exception as exc:
        return {
            'available': False,
            'strategy': strategy,
            'error': f'PageSpeed Insights unavailable: {str(exc)[:180]}',
        }


def _parse_crux_record(record: Dict[str, Any], scope: str) -> Dict[str, Any]:
    metrics_raw = record.get('metrics') or {}
    parsed = {}
    mapping = {
        'largest_contentful_paint': 'lcp',
        'interaction_to_next_paint': 'inp',
        'cumulative_layout_shift': 'cls',
        'first_contentful_paint': 'fcp',
        'experimental_time_to_first_byte': 'ttfb',
    }
    for crux_key, short_key in mapping.items():
        m = metrics_raw.get(crux_key)
        if not m:
            continue
        p75 = (m.get('percentiles') or {}).get('p75')
        hist = m.get('histogram') or []
        good_density = hist[0].get('density') if len(hist) >= 1 else None
        parsed[short_key] = {
            'p75': p75,
            'good_ratio': round(good_density * 100, 1) if isinstance(good_density, (int, float)) else None,
        }
    return {
        'available': bool(parsed),
        'scope': scope,
        'source': 'Chrome UX Report (Field Data)',
        'collection_period': record.get('collectionPeriod'),
        'metrics': parsed,
    }


def fetch_crux_field_data(url: str) -> Dict[str, Any]:
    """Query Chrome UX Report API for real-user field data (URL-level, then origin fallback)."""
    api_key = getattr(settings, 'CRUX_API_KEY', '').strip()
    if not api_key:
        return {
            'available': False,
            'source': 'Chrome UX Report (Field Data)',
            'message': 'CRUX_API_KEY / PAGESPEED_API_KEY is not configured. Field data unavailable.',
        }

    for scope, payload_key, value in (
        ('url', 'url', url),
        ('origin', 'origin', f'{urlparse(url).scheme}://{urlparse(url).netloc}'),
    ):
        try:
            resp = requests.post(
                CRUX_ENDPOINT,
                params={'key': api_key},
                json={payload_key: value},
                timeout=10,
            )
            if resp.status_code == 200:
                record = (resp.json() or {}).get('record')
                if record:
                    return _parse_crux_record(record, scope)
        except Exception:
            continue

    return {
        'available': False,
        'source': 'Chrome UX Report (Field Data)',
        'message': 'Not enough real-user data is available for this website.',
    }


def collect_playwright_network_waterfall(url: str) -> Dict[str, Any]:
    """Use Playwright + browser Navigation/Resource Timing APIs to capture network waterfall."""
    try:
        validated = validate_url_safety(url, resolve_dns=True)
    except URLSecurityError as exc:
        return {'available': False, 'error': str(exc), 'requests': []}

    target_host = (urlparse(validated).hostname or '').lower()
    response_meta: Dict[str, Dict[str, Any]] = {}

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
            context = browser.new_context(viewport={'width': 1440, 'height': 900})
            page = context.new_page()

            def _guard(route):
                req_url = route.request.url
                if req_url.startswith(('http://', 'https://')):
                    try:
                        validate_url_safety(req_url, resolve_dns=False)
                    except URLSecurityError:
                        route.abort()
                        return
                route.continue_()

            def _on_response(resp):
                try:
                    headers = resp.headers
                    response_meta[resp.url] = {
                        'status': resp.status,
                        'resource_type': resp.request.resource_type,
                        'cache_control': headers.get('cache-control', ''),
                        'content_encoding': headers.get('content-encoding', ''),
                    }
                except Exception:
                    pass

            page.route('**/*', _guard)
            page.on('response', _on_response)
            page.goto(validated, wait_until='load', timeout=25000)

            perf = page.evaluate(
                """() => {
                    const nav = performance.getEntriesByType('navigation')[0];
                    const resources = performance.getEntriesByType('resource').map(r => ({
                        url: r.name,
                        initiatorType: r.initiatorType,
                        startTime: Math.round(r.startTime),
                        duration: Math.round(r.duration),
                        transferSize: r.transferSize || 0,
                        encodedBodySize: r.encodedBodySize || 0,
                    }));
                    return {
                        docLoadMs: nav ? Math.round(nav.loadEventEnd - nav.startTime) : null,
                        domContentLoadedMs: nav ? Math.round(nav.domContentLoadedEventEnd - nav.startTime) : null,
                        ttfbMs: nav ? Math.round(nav.responseStart - nav.requestStart) : null,
                        resources
                    };
                }"""
            )
            context.close()
            browser.close()

        waterfall: List[Dict[str, Any]] = []
        total_bytes = 0
        third_party_count = 0

        for item in (perf.get('resources') or [])[:120]:
            r_url = item.get('url', '')
            r_host = (urlparse(r_url).hostname or '').lower()
            is_third_party = bool(r_host and r_host != target_host and not r_host.endswith('.' + target_host))
            if is_third_party:
                third_party_count += 1
            size = item.get('transferSize') or item.get('encodedBodySize') or 0
            total_bytes += size
            meta = response_meta.get(r_url, {})
            waterfall.append({
                'url': r_url[:500],
                'domain': r_host,
                'resource_type': meta.get('resource_type') or item.get('initiatorType') or 'other',
                'transfer_size': size,
                'start_time_ms': item.get('startTime', 0),
                'duration_ms': item.get('duration', 0),
                'status': meta.get('status'),
                'cache_control': meta.get('cache_control', ''),
                'content_encoding': meta.get('content_encoding', ''),
                'is_third_party': is_third_party,
            })

        return {
            'available': True,
            'collection_method': 'Playwright Chromium + Browser Resource Timing API',
            'diagnostics': {
                'document_load_ms': perf.get('docLoadMs'),
                'dom_content_loaded_ms': perf.get('domContentLoadedMs'),
                'ttfb_ms': perf.get('ttfbMs'),
                'total_requests': len(waterfall),
                'total_transfer_bytes': total_bytes,
                'third_party_requests': third_party_count,
            },
            'requests': waterfall,
        }
    except Exception as exc:
        return {
            'available': False,
            'collection_method': 'Playwright Chromium + Browser Resource Timing API',
            'error': str(exc)[:200],
            'diagnostics': {},
            'requests': [],
        }


def analyze_performance(website: Website, tracked_path: TrackedPath | None, url: str) -> PerformanceReport:
    """Run Mobile PSI, Desktop PSI, CrUX Field Data, and Playwright Waterfall concurrently."""
    with ThreadPoolExecutor(max_workers=4) as executor:
        f_mob = executor.submit(run_pagespeed_audit, url, 'mobile')
        f_desk = executor.submit(run_pagespeed_audit, url, 'desktop')
        f_crux = executor.submit(fetch_crux_field_data, url)
        f_pw = executor.submit(collect_playwright_network_waterfall, url)

        mobile_data = f_mob.result()
        desktop_data = f_desk.result()
        crux_data = f_crux.result()
        pw_data = f_pw.result()

    mob_scores = mobile_data.get('scores') or {}
    desk_scores = desktop_data.get('scores') or {}

    return PerformanceReport.objects.create(
        website=website,
        tracked_path=tracked_path,
        url=url,
        mobile_score=mob_scores.get('performance'),
        desktop_score=desk_scores.get('performance'),
        accessibility_score=mob_scores.get('accessibility') or desk_scores.get('accessibility'),
        best_practices_score=mob_scores.get('best_practices') or desk_scores.get('best_practices'),
        seo_score=mob_scores.get('seo') or desk_scores.get('seo'),
        mobile_data=mobile_data,
        desktop_data=desktop_data,
        lighthouse_data={
            'opportunities': mobile_data.get('opportunities') or desktop_data.get('opportunities') or [],
            'diagnostics': mobile_data.get('diagnostics') or desktop_data.get('diagnostics') or [],
        },
        crux_data=crux_data,
        network_waterfall=pw_data.get('requests') or [],
        browser_diagnostics=pw_data.get('diagnostics') or {},
    )
