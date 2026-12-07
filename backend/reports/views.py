from django.http import HttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from websites.models import Website
from .models import IntelligenceReport
from .serializers import IntelligenceReportSerializer
from .services import (
    build_csv_report_text,
    build_pdf_report_bytes,
    gather_website_intelligence,
    generate_ai_website_intelligence,
)


class ReportListView(generics.ListAPIView):
    serializer_class = IntelligenceReportSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = IntelligenceReport.objects.select_related('website')
        website_id = self.request.query_params.get('website_id')
        if website_id:
            qs = qs.filter(website_id=website_id)
        return qs[:50]


class WebsiteIntelligenceSummaryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        website = Website.objects.filter(pk=website_id).first() if website_id else None
        if not website:
            return Response({'detail': 'Valid website_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(gather_website_intelligence(website))


class AIWebsiteAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        website_id = request.data.get('website_id')
        website = Website.objects.filter(pk=website_id).first() if website_id else None
        if not website:
            return Response({'detail': 'Valid website_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        ai_report = generate_ai_website_intelligence(website)
        intel = gather_website_intelligence(website)
        report = IntelligenceReport.objects.create(
            website=website,
            user=request.user if request.user.is_authenticated else None,
            summary_scores=intel['scores'],
            ai_report=ai_report,
        )
        return Response(IntelligenceReportSerializer(report).data, status=status.HTTP_201_CREATED)


class ReportExportView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        website_id = request.data.get('website_id')
        fmt = (request.data.get('format') or 'json').lower()
        website = Website.objects.filter(pk=website_id).first() if website_id else None
        if not website:
            return Response({'detail': 'Valid website_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        latest_ai = IntelligenceReport.objects.filter(website=website).first()
        ai_data = latest_ai.ai_report if latest_ai else None

        if fmt == 'pdf':
            pdf_bytes = build_pdf_report_bytes(website, ai_data)
            resp = HttpResponse(pdf_bytes, content_type='application/pdf')
            resp['Content-Disposition'] = f'attachment; filename="webtrace_{website.normalized_domain}.pdf"'
            return resp
        if fmt == 'csv':
            csv_text = build_csv_report_text(website)
            resp = HttpResponse(csv_text, content_type='text/csv; charset=utf-8')
            resp['Content-Disposition'] = f'attachment; filename="webtrace_{website.normalized_domain}.csv"'
            return resp

        data = gather_website_intelligence(website)
        data['ai_report'] = ai_data
        return Response(data)
