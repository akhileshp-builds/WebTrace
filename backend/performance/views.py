from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError
from websites.services import resolve_target_website_and_path
from .models import PerformanceReport
from .serializers import PerformanceReportSerializer
from .services import analyze_performance


class PerformanceAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            website, tracked_path, target_url = resolve_target_website_and_path(
                website_id=request.data.get('website_id'),
                page_id=request.data.get('page_id'),
                raw_url=request.data.get('url', ''),
            )
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        report = analyze_performance(website, tracked_path, target_url)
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
