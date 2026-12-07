from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError, normalize_user_url
from websites.models import TrackedPath, Website
from .models import PerformanceReport
from .serializers import PerformanceReportSerializer
from .services import analyze_performance


class PerformanceAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        website_id = request.data.get('website_id')
        page_id = request.data.get('page_id')
        raw_url = request.data.get('url', '')

        website = Website.objects.filter(pk=website_id).first() if website_id else None
        tracked_path = TrackedPath.objects.filter(pk=page_id).first() if page_id else None

        if tracked_path and not website:
            website = tracked_path.website
        if not raw_url and tracked_path:
            raw_url = tracked_path.normalized_url
        elif not raw_url and website:
            raw_url = website.original_url

        try:
            norm = normalize_user_url(raw_url, resolve_dns=True)
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if not website:
            website, _ = Website.objects.get_or_create(
                normalized_domain=norm.normalized_domain,
                defaults={
                    'domain': norm.domain,
                    'original_url': f'{norm.scheme}://{norm.domain}/',
                },
            )
        if not tracked_path:
            tracked_path, _ = TrackedPath.objects.get_or_create(
                website=website,
                path=norm.path[:1500],
                defaults={
                    'normalized_url': norm.normalized_url[:2048],
                    'is_homepage': norm.is_homepage,
                },
            )

        report = analyze_performance(website, tracked_path, norm.normalized_url)
        return Response(PerformanceReportSerializer(report).data, status=status.HTTP_201_CREATED)


class PerformanceDetailView(generics.RetrieveAPIView):
    queryset = PerformanceReport.objects.select_related('website', 'tracked_path')
    serializer_class = PerformanceReportSerializer
    permission_classes = [permissions.AllowAny]


class PerformanceLatestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        page_id = request.query_params.get('page_id')
        qs = PerformanceReport.objects.select_related('website', 'tracked_path')
        if page_id:
            qs = qs.filter(tracked_path_id=page_id)
        elif website_id:
            qs = qs.filter(website_id=website_id)
        report = qs.first()
        if not report:
            return Response({'available': False, 'report': None})
        return Response({'available': True, 'report': PerformanceReportSerializer(report).data})
