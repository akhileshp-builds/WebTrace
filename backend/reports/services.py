import csv
import io
import json
from typing import Any, Dict
from xml.sax.saxutils import escape

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from accessibility.models import AccessibilityReport
from crawler.models import CrawlJob, MobileCheckReport
from performance.models import PerformanceReport
from security.models import SecurityReport
from seo.models import SEOReport
from snapshots.models import Snapshot
from technology.models import TechnologyProfile
from websites.models import Website


def gather_website_intelligence(website: Website) -> Dict[str, Any]:
    """Aggregate the latest persisted audits and historical metrics for a Website."""
    perf = PerformanceReport.objects.filter(website=website).first()
    seo = SEOReport.objects.filter(website=website).first()
    sec = SecurityReport.objects.filter(website=website).first()
    tech = TechnologyProfile.objects.filter(website=website).first()
    acc = AccessibilityReport.objects.filter(website=website).first()
    crawl = CrawlJob.objects.filter(website=website).first()
    mobile = MobileCheckReport.objects.filter(website=website).first()

    snap_count = Snapshot.objects.filter(website=website).count()
    first_snap = Snapshot.objects.filter(website=website).order_by('captured_at').first()
    latest_snap = Snapshot.objects.filter(website=website).order_by('-captured_at').first()

    perf_score = perf.mobile_score if perf and perf.mobile_score is not None else (perf.desktop_score if perf else None)
    acc_score = (acc.score if acc and acc.score is not None else (perf.accessibility_score if perf else None))
    seo_score = (seo.overall_score if seo and seo.overall_score is not None else (perf.seo_score if perf else None))
    sec_score = sec.score if sec else None

    return {
        'website': {
            'id': website.id,
            'domain': website.normalized_domain,
            'original_url': website.original_url,
            'title': website.title,
            'favicon_url': website.favicon_url,
            'live_status_code': website.live_status_code,
            'live_checked_at': website.live_checked_at.isoformat() if website.live_checked_at else None,
            'historical_snapshots': snap_count,
            'discovered_pages': website.tracked_paths.count(),
            'first_capture': first_snap.captured_at.isoformat() if first_snap else None,
            'latest_capture': latest_snap.captured_at.isoformat() if latest_snap else None,
        },
        'scores': {
            'performance': perf_score,
            'seo': seo_score,
            'accessibility': acc_score,
            'security': sec_score,
            'geo_aeo': seo.geo_aeo_score if seo else None,
        },
        'detected_stack': {
            'cms': tech.detected_cms if tech else '',
            'framework': tech.detected_framework if tech else '',
            'analytics': tech.detected_analytics if tech else [],
            'technologies_count': len(tech.detected_technologies) if tech else 0,
        },
        'latest_audits': {
            'performance_id': perf.id if perf else None,
            'seo_id': seo.id if seo else None,
            'security_id': sec.id if sec else None,
            'technology_id': tech.id if tech else None,
            'accessibility_id': acc.id if acc else None,
            'crawl_id': crawl.id if crawl else None,
            'mobile_id': mobile.id if mobile else None,
        },
        'evidence_snapshot': {
            'seo_recommendations': (seo.recommendations if seo else [])[:8],
            'security_missing_headers': (sec.audit_results.get('missing_headers') if sec else [])[:6],
            'accessibility_checks': (acc.audit_results.get('checks') if acc else [])[:7],
            'performance_opportunities': (perf.lighthouse_data.get('opportunities') if perf else [])[:6],
            'technologies': (tech.detected_technologies if tech else [])[:15],
        },
    }


def generate_ai_website_intelligence(website: Website) -> Dict[str, Any]:
    """Generate a grounded Gemini AI Website Intelligence Report from real persisted audits."""
    intel = gather_website_intelligence(website)
    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        return {
            'status': 'unconfigured',
            'executive_summary': (
                f"Gemini AI is not enabled (GEMINI_API_KEY is not configured on the server). "
                f"Collected metrics for {website.normalized_domain}: "
                f"Performance={intel['scores']['performance']}, SEO={intel['scores']['seo']}, "
                f"Accessibility={intel['scores']['accessibility']}, Security={intel['scores']['security']}."
            ),
            'confirmed_facts': [
                f"Domain: {website.normalized_domain}",
                f"Historical snapshots discovered: {intel['website']['historical_snapshots']}",
                f"Discovered inner pages: {intel['website']['discovered_pages']}",
            ],
            'likely_observations': [],
            'missing_data': [k for k, v in intel['scores'].items() if v is None],
            'prioritized_action_plan': [
                rec.get('recommendation')
                for rec in intel['evidence_snapshot']['seo_recommendations'][:5]
                if rec.get('recommendation')
            ],
        }

    prompt = (
        "You are WebTrace's Principal Website Intelligence Analyst. Analyze ONLY the provided real audit data. "
        "NEVER invent audit scores, technologies, or issues not present in the JSON. "
        "Explicitly distinguish confirmed facts, likely observations, recommendations, and missing data.\n\n"
        "Return valid JSON with exact keys:\n"
        "{\n"
        '  "executive_summary": "...",\n'
        '  "website_profile": "...",\n'
        '  "technical_overview": "...",\n'
        '  "confirmed_facts": ["..."],\n'
        '  "likely_observations": ["..."],\n'
        '  "performance_recommendations": ["..."],\n'
        '  "seo_recommendations": ["..."],\n'
        '  "accessibility_recommendations": ["..."],\n'
        '  "security_observations": ["..."],\n'
        '  "ai_search_readiness": "...",\n'
        '  "historical_evolution_summary": "...",\n'
        '  "prioritized_action_plan": ["..."],\n'
        '  "missing_data": ["..."]\n'
        "}\n\n"
        f"DATA:\n{json.dumps(intel, default=str)}"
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
        return parsed
    except Exception as exc:
        return {
            'status': 'error',
            'executive_summary': 'AI intelligence generation temporarily unavailable.',
            'error_detail': str(exc)[:180],
            'confirmed_facts': [],
            'missing_data': [k for k, v in intel['scores'].items() if v is None],
        }


def build_pdf_report_bytes(website: Website, ai_report: Dict[str, Any] | None = None) -> bytes:
    """Generate a clean multi-section PDF Website Intelligence Report using ReportLab."""
    intel = gather_website_intelligence(website)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f'WebTrace Intelligence Report - {website.normalized_domain}')
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('WTTitle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#111111'))
    h2_style = ParagraphStyle('WTH2', parent=styles['Heading2'], fontSize=13, spaceBefore=12, spaceAfter=6)
    body_style = styles['BodyText']

    story = [
        Paragraph(f'WebTrace Intelligence Report: {website.normalized_domain}', title_style),
        Paragraph(f"URL: {website.original_url} | Live HTTP: {website.live_status_code or 'N/A'}", body_style),
        Spacer(1, 12),
        Paragraph('Category Scores', h2_style),
    ]

    scores = intel['scores']
    score_rows = [
        ['Category', 'Score'],
        ['Performance', str(scores['performance']) if scores['performance'] is not None else 'Not Available'],
        ['SEO', str(scores['seo']) if scores['seo'] is not None else 'Not Available'],
        ['Accessibility', str(scores['accessibility']) if scores['accessibility'] is not None else 'Not Available'],
        ['Security', str(scores['security']) if scores['security'] is not None else 'Not Available'],
        ['GEO / AEO Readiness', str(scores['geo_aeo']) if scores['geo_aeo'] is not None else 'Not Available'],
    ]
    tbl = Table(score_rows, colWidths=[220, 140])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#121215')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    story.append(Paragraph('Historical & Discovery Metrics', h2_style))
    story.append(Paragraph(
        f"Snapshots: {intel['website']['historical_snapshots']} | "
        f"Discovered Inner Pages: {intel['website']['discovered_pages']} | "
        f"First Capture: {intel['website']['first_capture'] or 'N/A'}",
        body_style,
    ))

    if ai_report and ai_report.get('executive_summary'):
        story.append(Paragraph('AI Executive Summary', h2_style))
        story.append(Paragraph(escape(str(ai_report['executive_summary'])), body_style))

    recs = intel['evidence_snapshot']['seo_recommendations']
    if recs:
        story.append(Paragraph('Top SEO Recommendations', h2_style))
        for r in recs:
            line = f"- [{r.get('priority', 'medium').upper()}] {r.get('title')}: {r.get('recommendation')}"
            story.append(Paragraph(escape(line), body_style))

    doc.build(story)
    return buf.getvalue()


def build_csv_report_text(website: Website) -> str:
    intel = gather_website_intelligence(website)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Metric', 'Value'])
    writer.writerow(['Domain', intel['website']['domain']])
    writer.writerow(['Live HTTP Status', intel['website']['live_status_code'] or 'N/A'])
    writer.writerow(['Historical Snapshots', intel['website']['historical_snapshots']])
    writer.writerow(['Discovered Pages', intel['website']['discovered_pages']])
    for k, v in intel['scores'].items():
        writer.writerow([f'Score - {k}', v if v is not None else 'Not Available'])
    for tech in intel['evidence_snapshot']['technologies']:
        writer.writerow([f"Tech ({tech.get('category')})", f"{tech.get('name')} [{tech.get('confidence')}]"])
    return output.getvalue()
