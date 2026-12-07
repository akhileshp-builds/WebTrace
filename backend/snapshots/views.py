import re
import requests
from bs4 import BeautifulSoup
from django.core.files.base import ContentFile
from django.http import HttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .capture_service import extract_html_intelligence
from .models import SavedSnapshot, Snapshot
from .serializers import SavedSnapshotSerializer, SnapshotDetailSerializer, SnapshotSerializer


class SnapshotDetailView(generics.RetrieveAPIView):
    queryset = Snapshot.objects.select_related('website', 'tracked_path')
    serializer_class = SnapshotDetailSerializer
    permission_classes = [permissions.AllowAny]


class SnapshotMetadataView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        snap = Snapshot.objects.filter(pk=pk).select_related('website', 'tracked_path').first()
        if not snap:
            return Response({'detail': 'Snapshot not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            'id': snap.id,
            'provider': snap.provider,
            'snapshot_type': snap.snapshot_type,
            'captured_at': snap.captured_at,
            'status_code': snap.status_code,
            'availability_status': snap.availability_status,
            'capture_status': snap.capture_status,
            'page_metadata': snap.page_metadata,
        })


class SnapshotViewerView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        snap = Snapshot.objects.filter(pk=pk).select_related('website', 'tracked_path').first()
        if not snap:
            return Response({'detail': 'Snapshot not found.'}, status=status.HTTP_404_NOT_FOUND)

        prev_snap = (
            Snapshot.objects.filter(tracked_path=snap.tracked_path, captured_at__lt=snap.captured_at)
            .order_by('-captured_at')
            .values_list('id', flat=True)
            .first()
        )
        next_snap = (
            Snapshot.objects.filter(tracked_path=snap.tracked_path, captured_at__gt=snap.captured_at)
            .order_by('captured_at')
            .values_list('id', flat=True)
            .first()
        )

        data = SnapshotDetailSerializer(snap, context={'request': request}).data
        data['previous_snapshot_id'] = prev_snap
        data['next_snapshot_id'] = next_snap
        return Response(data)


class SnapshotHtmlContentView(APIView):
    """Serve stored WebTrace HTML inside a sandboxed response (no inline script execution on app origin)."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        snap = Snapshot.objects.filter(pk=pk).first()
        if not snap or not snap.html_file:
            return Response({'detail': 'HTML snapshot not available.'}, status=status.HTTP_404_NOT_FOUND)
        with snap.html_file.open('rb') as f:
            content = f.read()
        resp = HttpResponse(content, content_type='text/html; charset=utf-8')
        resp['Content-Security-Policy'] = "default-src 'none'; img-src * data:; style-src 'unsafe-inline' *;"
        return resp


def _sanitize_replay_html(raw_html: str, base_url: str) -> str:
    """Strip scripts, meta-refresh redirects, and inline event handlers for safe same-origin iframe replay."""
    soup = BeautifulSoup(raw_html or '', 'lxml')

    for tag in soup(['script', 'noscript']):
        tag.decompose()

    # Remove meta refresh / CSP / X-Frame-Options tags that could redirect or block framing
    for meta in soup.find_all('meta'):
        http_equiv = (meta.get('http-equiv') or '').lower()
        if http_equiv in ('refresh', 'content-security-policy', 'x-frame-options'):
            meta.decompose()

    # Strip inline event handlers, javascript: links, and lazy-load images so iframe onLoad fires fast
    for el in soup.find_all(True):
        for attr in list(el.attrs.keys()):
            if attr.lower().startswith('on'):
                del el.attrs[attr]
        if el.name == 'a' and el.get('href', '').strip().lower().startswith('javascript:'):
            el['href'] = '#'
        if el.name == 'img' and not el.get('loading'):
            el['loading'] = 'lazy'

    # Ensure relative CSS/images resolve against the archive or original URL
    if soup.head:
        for existing_base in soup.head.find_all('base'):
            existing_base.decompose()
        base_tag = soup.new_tag('base', href=base_url)
        soup.head.insert(0, base_tag)

    return str(soup)


class SnapshotReplayView(APIView):
    """
    Same-origin sanitized archive replay proxy.
    Fetches & sanitizes historical archive HTML server-side so it renders inside WebTrace
    without X-Frame-Options blocks or external redirects.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        snap = Snapshot.objects.filter(pk=pk).first()
        if not snap:
            return Response({'detail': 'Snapshot not found.'}, status=status.HTTP_404_NOT_FOUND)

        raw_html = ''
        base_url = snap.archived_url or snap.original_url

        if snap.html_file:
            with snap.html_file.open('rb') as f:
                raw_html = f.read().decode('utf-8', errors='replace')
            if snap.provider == 'webtrace':
                base_url = snap.original_url
        elif snap.archived_url and snap.archived_url.startswith(
            ('https://web.archive.org/web/', 'http://web.archive.org/web/', 'https://arquivo.pt/')
        ):
            fetch_url = snap.archived_url
            if snap.provider == 'wayback' and snap.timestamp:
                # Use Wayback `id_` raw mode to get clean archived HTML without toolbar/JS wrapper
                fetch_url = re.sub(
                    r'(https?://web\.archive\.org/web/\d+)(?:[a-z_]+)?/',
                    r'\1id_/',
                    snap.archived_url,
                    count=1,
                )
            try:
                upstream = requests.get(
                    fetch_url,
                    headers={'User-Agent': 'WebTrace/1.0 (+https://webtrace.local)'},
                    timeout=9,
                )
                upstream.raise_for_status()
                if len(upstream.content) > 5 * 1024 * 1024:
                    raise ValueError('Archived response exceeds 5MB replay limit.')
                raw_html = upstream.text

                # Cache fetched HTML & extracted intelligence for fast future replays/diffs
                try:
                    text, meta = extract_html_intelligence(raw_html, snap.original_url)
                    existing_meta = dict(snap.page_metadata or {})
                    existing_meta.update(meta)
                    snap.extracted_text = text
                    snap.page_metadata = existing_meta
                    snap.html_file.save(
                        f'archive_{snap.id}_{snap.timestamp or "snap"}.html',
                        ContentFile(raw_html.encode('utf-8', errors='replace')),
                        save=False,
                    )
                    snap.save(update_fields=['extracted_text', 'page_metadata', 'html_file'])
                except Exception:
                    pass
            except Exception as exc:
                err_html = (
                    '<!doctype html><html><body style="background:#0B0D10;color:#E4E4E7;'
                    'font-family:Inter,sans-serif;display:flex;align-items:center;'
                    'justify-content:center;height:100vh;margin:0;padding:24px;text-align:center;">'
                    '<div style="max-width:420px;border:1px solid #242429;background:#13161C;'
                    'padding:24px;border-radius:12px;">'
                    '<div style="color:#FF5500;font-weight:600;margin-bottom:8px;">Archive Replay Unavailable</div>'
                    f'<div style="font-size:13px;color:#A1A1AA;">Could not retrieve archived content: {str(exc)[:140]}</div>'
                    '</div></body></html>'
                )
                resp = HttpResponse(err_html, content_type='text/html; charset=utf-8')
                resp['X-Frame-Options'] = 'SAMEORIGIN'
                return resp
        else:
            return Response({'detail': 'Replayable HTML not available for this snapshot.'}, status=status.HTTP_404_NOT_FOUND)

        sanitized = _sanitize_replay_html(raw_html, base_url)
        resp = HttpResponse(sanitized, content_type='text/html; charset=utf-8')
        resp['Content-Security-Policy'] = (
            "default-src 'none'; img-src * data:; style-src 'unsafe-inline' *; font-src * data:;"
        )
        resp['X-Frame-Options'] = 'SAMEORIGIN'
        return resp


class SavedSnapshotListView(generics.ListAPIView):
    serializer_class = SavedSnapshotSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedSnapshot.objects.filter(user=self.request.user).select_related(
            'snapshot', 'snapshot__website', 'snapshot__tracked_path'
        )


class ToggleSaveSnapshotView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        snap = Snapshot.objects.filter(pk=pk).first()
        if not snap:
            return Response({'detail': 'Snapshot not found.'}, status=status.HTTP_404_NOT_FOUND)

        existing = SavedSnapshot.objects.filter(user=request.user, snapshot=snap).first()
        if existing:
            existing.delete()
            return Response({'saved': False, 'detail': 'Snapshot removed from saved list.'})

        SavedSnapshot.objects.create(
            user=request.user,
            snapshot=snap,
            notes=request.data.get('notes', ''),
        )
        return Response({'saved': True, 'detail': 'Snapshot saved.'}, status=status.HTTP_201_CREATED)
