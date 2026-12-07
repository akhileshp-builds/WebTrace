from django.http import HttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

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
