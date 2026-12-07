from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from security.url_security_service import URLSecurityError, normalize_user_url
from snapshots.models import Snapshot
from .services.archive_service import query_all_archive_providers
from .services.commoncrawl_service import fetch_warc_record_preview


class ArchiveSearchView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_url = request.data.get('url', '')
        date_from = request.data.get('date_from')
        date_to = request.data.get('date_to')
        try:
            norm = normalize_user_url(raw_url, resolve_dns=False)
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        result = query_all_archive_providers(
            norm.normalized_url,
            date_from=date_from,
            date_to=date_to,
        )
        return Response({
            'normalized_url': norm.normalized_url,
            'domain': norm.normalized_domain,
            'is_homepage': norm.is_homepage,
            **result,
        })


class ArchiveProvidersView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            'providers': [
                {
                    'id': 'wayback',
                    'name': 'Internet Archive Wayback Machine',
                    'type': 'historical_archive',
                    'supports_replay': True,
                    'supports_discovery': True,
                    'homepage': 'https://web.archive.org/',
                },
                {
                    'id': 'arquivo',
                    'name': 'Arquivo.pt',
                    'type': 'historical_archive',
                    'supports_replay': True,
                    'supports_discovery': True,
                    'homepage': 'https://arquivo.pt/',
                },
                {
                    'id': 'commoncrawl',
                    'name': 'Common Crawl',
                    'type': 'historical_archive',
                    'supports_replay': False,
                    'supports_discovery': True,
                    'note': 'Provides raw WARC crawl index records and metadata rather than direct web replay.',
                    'homepage': 'https://commoncrawl.org/',
                },
                {
                    'id': 'webtrace',
                    'name': 'WebTrace Capture Engine',
                    'type': 'webtrace_capture',
                    'supports_replay': True,
                    'supports_discovery': True,
                },
            ]
        })


class ArchiveHistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        raw_url = request.query_params.get('url', '')
        if not raw_url:
            return Response({'detail': 'Query parameter "url" is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            norm = normalize_user_url(raw_url, resolve_dns=False)
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        result = query_all_archive_providers(norm.normalized_url)
        return Response(result)


class CommonCrawlWarcPreviewView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        snapshot_id = request.data.get('snapshot_id')
        if not snapshot_id:
            return Response({'detail': 'snapshot_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        snap = Snapshot.objects.filter(id=snapshot_id, provider='commoncrawl').first()
        if not snap:
            return Response({'detail': 'Common Crawl snapshot not found.'}, status=status.HTTP_404_NOT_FOUND)

        raw = (snap.page_metadata or {}).get('raw_provider_metadata', {})
        filename = raw.get('filename')
        offset = raw.get('offset')
        length = raw.get('length')
        if not filename or offset is None or length is None:
            return Response(
                {'detail': 'WARC offset/length metadata is unavailable for this record.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            html_snippet = fetch_warc_record_preview(filename, int(offset), int(length))
            return Response({'html_preview': html_snippet, 'filename': filename})
        except Exception as exc:
            return Response(
                {'detail': f'Could not fetch WARC record: {exc}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )
