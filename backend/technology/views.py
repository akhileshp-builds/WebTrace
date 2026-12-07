from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError, normalize_user_url
from websites.models import Website
from .models import TechnologyProfile
from .serializers import TechnologyProfileSerializer
from .services import detect_technologies


class TechnologyDetectView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        website_id = request.data.get('website_id')
        raw_url = request.data.get('url', '')
        website = Website.objects.filter(pk=website_id).first() if website_id else None
        if not raw_url and website:
            raw_url = website.original_url

        try:
            norm = normalize_user_url(raw_url, resolve_dns=True)
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if not website:
            website, _ = Website.objects.get_or_create(
                normalized_domain=norm.normalized_domain,
                defaults={'domain': norm.domain, 'original_url': f'{norm.scheme}://{norm.domain}/'},
            )

        try:
            profile = detect_technologies(website, norm.normalized_url)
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
