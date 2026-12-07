from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError
from websites.services import resolve_target_website_and_path
from .models import TechnologyProfile
from .serializers import TechnologyProfileSerializer
from .services import detect_technologies


class TechnologyDetectView(APIView):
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
            profile = detect_technologies(website, target_url)
            return Response(TechnologyProfileSerializer(profile).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({'detail': f'Technology detection failed: {str(exc)[:180]}'}, status=status.HTTP_502_BAD_GATEWAY)


class TechnologyLatestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        website_id = request.query_params.get('website_id')
        profile = TechnologyProfile.objects.filter(website_id=website_id).first() if website_id else None
        if not profile:
            return Response({'available': False, 'profile': None})
        return Response({'available': True, 'profile': TechnologyProfileSerializer(profile).data})
