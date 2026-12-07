from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError
from websites.services import resolve_target_website_and_path
from .models import SecurityReport
from .serializers import SecurityReportSerializer
from .services import analyze_website_security


class SecurityAnalyzeView(APIView):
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
            report = analyze_website_security(website, target_url)
            return Response(SecurityReportSerializer(report).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({'detail': f'Security analysis failed: {str(exc)[:180]}'}, status=status.HTTP_502_BAD_GATEWAY)


class SecurityLatestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        report = SecurityReport.objects.filter(website_id=website_id).first() if website_id else None
        if not report:
            return Response({'available': False, 'report': None})
        return Response({'available': True, 'report': SecurityReportSerializer(report).data})
