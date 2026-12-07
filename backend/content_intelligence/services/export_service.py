import csv
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from content_intelligence.models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentQualityFinding,
    DuplicateContentFinding,
    KeywordFinding,
    PlagiarismFinding,
)


def build_content_pdf_bytes(analysis: ContentAnalysis) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f'WebTrace Content Intelligence - {analysis.website.normalized_domain}')
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle('WTH1', parent=styles['Heading1'], fontSize=17, textColor=colors.HexColor('#111111'))
    h2 = ParagraphStyle('WTH2', parent=styles['Heading2'], fontSize=13, spaceBefore=12, spaceAfter=6)
    body = styles['BodyText']

    metrics = analysis.summary_metrics or {}
    story = [
        Paragraph(escape(f'WebTrace Content Intelligence Report: {analysis.website.normalized_domain}'), h1),
        Paragraph(escape(f'Analysis ID: {analysis.id} | Status: {analysis.analysis_status} | Pages Analyzed: {analysis.analyzed_pages}'), body),
        Spacer(1, 12),
        Paragraph('Summary Metrics (Verified Algorithmic Calculations)', h2),
    ]

    rows = [['Metric', 'Value']]
    for k, v in metrics.items():
        rows.append([k.replace('_', ' ').title(), str(v if v is not None else 'Not Available')])
    tbl = Table(rows, colWidths=[260, 140])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#121215')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    dups = DuplicateContentFinding.objects.filter(content_analysis=analysis).select_related('page_a', 'page_b')[:15]
    if dups:
        story.append(Paragraph('Duplicate & Thin Content Findings', h2))
        for d in dups:
            target = d.page_b.path if d.page_b else 'Single Page'
            story.append(Paragraph(escape(f'- [{d.severity.upper()}] {d.page_a.path} vs {target}: {d.similarity_percentage}% ({d.detection_method})'), body))

    kws = KeywordFinding.objects.filter(content_analysis=analysis).select_related('tracked_path')[:15]
    if kws:
        story.append(Paragraph('Top Extracted Keywords (Calculated from Extracted Text)', h2))
        for k in kws:
            story.append(Paragraph(escape(f'- {k.keyword} ({k.tracked_path.path}): freq={k.frequency}, density={k.density}%, placements={", ".join(k.placements)}'), body))

    plag = PlagiarismFinding.objects.filter(content_analysis=analysis).select_related('original_page')[:10]
    if plag:
        story.append(Paragraph('External Similarity Checks', h2))
        for p in plag:
            story.append(Paragraph(escape(f'- {p.original_page.path} [{p.match_type}] ({p.provider}): {p.source_url or p.verification_status}'), body))

    qual = ContentQualityFinding.objects.filter(content_analysis=analysis).select_related('tracked_path')[:15]
    if qual:
        story.append(Paragraph('Content Quality Findings', h2))
        for q in qual:
            story.append(Paragraph(escape(f'- [{q.severity.upper()}] {q.tracked_path.path}: {q.description}'), body))

    ai = analysis.ai_recommendations or {}
    if ai.get('summary'):
        story.append(Paragraph('AI-Generated Summary & Recommendations', h2))
        story.append(Paragraph(escape(str(ai['summary'])), body))

    doc.build(story)
    return buf.getvalue()


def build_content_csv_text(analysis: ContentAnalysis) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['Section', 'Page', 'Detail', 'Metric/Severity', 'Recommendation'])

    for d in DuplicateContentFinding.objects.filter(content_analysis=analysis).select_related('page_a', 'page_b'):
        writer.writerow(['Duplicate', d.page_a.path, d.page_b.path if d.page_b else '', f'{d.similarity_percentage}% ({d.detection_method})', d.suggested_action])
    for k in KeywordFinding.objects.filter(content_analysis=analysis).select_related('tracked_path'):
        writer.writerow(['Keyword', k.tracked_path.path, k.keyword, f'freq={k.frequency}; density={k.density}%', ', '.join(k.placements)])
    for c in CannibalizationFinding.objects.filter(content_analysis=analysis):
        writer.writerow(['Cannibalization', '', c.keyword, f'{c.overlap_percentage}% overlap', c.recommendation])
    for q in ContentQualityFinding.objects.filter(content_analysis=analysis).select_related('tracked_path'):
        writer.writerow(['Quality', q.tracked_path.path, q.description, q.severity, q.recommendation])
    for p in PlagiarismFinding.objects.filter(content_analysis=analysis).select_related('original_page'):
        writer.writerow(['External Match', p.original_page.path, p.source_url or p.verification_status, f'{p.match_type} ({p.similarity_percentage}%)', p.provider])

    return out.getvalue()
