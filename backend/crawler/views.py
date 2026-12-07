from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError
from websites.services import resolve_target_website_and_path
from .models import CrawlJob, MobileCheckReport
from .serializers import CrawlJobSerializer, MobileCheckReportSerializer
from .services import analyze_mobile_responsiveness, run_internal_crawl


class CrawlerStartView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        max_pages = request.data.get('max_pages', 12)
        try:
            website, _, _ = resolve_target_website_and_path(
                website_id=request.data.get('website_id'),
                raw_url=request.data.get('url', ''),
            )
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        job = run_internal_crawl(website, max_pages=max_pages)
        return Response(CrawlJobSerializer(job).data, status=status.HTTP_201_CREATED)


class CrawlerDetailView(generics.RetrieveAPIView):
    queryset = CrawlJob.objects.select_related('website')
    serializer_class = CrawlJobSerializer
    permission_classes = [permissions.AllowAny]


class CrawlerLatestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        job = CrawlJob.objects.filter(website_id=website_id).first() if website_id else None
        if not job:
            return Response({'available': False, 'job': None})
        return Response({'available': True, 'job': CrawlJobSerializer(job).data})


class MobileAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            website, _, target_url = resolve_target_website_and_path(
                website_id=request.data.get('website_id'),
                raw_url=request.data.get('url', ''),
            )
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            report = analyze_mobile_responsiveness(website, target_url)
            return Response(MobileCheckReportSerializer(report, context={'request': request}).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({'detail': f'Mobile analysis failed: {str(exc)[:180]}'}, status=status.HTTP_502_BAD_GATEWAY)


class MobileLatestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        report = MobileCheckReport.objects.filter(website_id=website_id).first() if website_id else None
        if not report:
            return Response({'available': False, 'report': None})
        return Response({'available': True, 'report': MobileCheckReportSerializer(report, context={'request': request}).data})
