from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from snapshots.models import Snapshot
from .gemini_service import generate_gemini_change_report
from .models import ChangeLog, Comparison
from .serializers import ChangeLogSerializer, ComparisonSerializer
from .services import compute_snapshot_diff


class ComparisonListCreateView(generics.ListCreateAPIView):
    serializer_class = ComparisonSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Comparison.objects.filter(user=self.request.user).select_related(
                'snapshot_a', 'snapshot_b', 'snapshot_a__website', 'snapshot_b__website'
            )
        return Comparison.objects.none()

    def create(self, request, *args, **kwargs):
        snap_a_id = request.data.get('snapshot_a')
        snap_b_id = request.data.get('snapshot_b')
        comp_type = request.data.get('comparison_type', 'side_by_side')
        is_saved = bool(request.data.get('is_saved', False))

        snap_a = Snapshot.objects.filter(pk=snap_a_id).select_related('website', 'tracked_path').first()
        snap_b = Snapshot.objects.filter(pk=snap_b_id).select_related('website', 'tracked_path').first()
        if not snap_a or not snap_b:
            return Response(
                {'detail': 'Both snapshot_a and snapshot_b must reference valid snapshots.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        diff_result = compute_snapshot_diff(snap_a, snap_b)
        comparison = Comparison.objects.create(
            user=request.user if request.user.is_authenticated else None,
            snapshot_a=snap_a,
            snapshot_b=snap_b,
            comparison_type=comp_type,
            diff_result=diff_result,
            is_saved=is_saved,
        )
        return Response(
            ComparisonSerializer(comparison, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ComparisonDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComparisonSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Comparison.objects.select_related('snapshot_a', 'snapshot_b')


class ComparisonAnalyzeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        comparison = Comparison.objects.filter(pk=pk).select_related(
            'snapshot_a', 'snapshot_b', 'snapshot_a__website', 'snapshot_a__tracked_path'
        ).first()
        if not comparison:
            return Response({'detail': 'Comparison not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not comparison.diff_result:
            comparison.diff_result = compute_snapshot_diff(comparison.snapshot_a, comparison.snapshot_b)

        report = generate_gemini_change_report(
            comparison.snapshot_a,
            comparison.snapshot_b,
            comparison.diff_result,
        )
        comparison.generated_report = report
        comparison.save(update_fields=['diff_result', 'generated_report'])
        return Response(ComparisonSerializer(comparison, context={'request': request}).data)


class ChangeLogListView(generics.ListAPIView):
    serializer_class = ChangeLogSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = ChangeLog.objects.select_related('website', 'tracked_path')
        website_id = self.request.query_params.get('website_id')
        page_id = self.request.query_params.get('page_id')
        if website_id:
            qs = qs.filter(website_id=website_id)
        if page_id:
            qs = qs.filter(tracked_path_id=page_id)
        return qs[:100]
