from rest_framework import serializers
from snapshots.serializers import SnapshotSerializer
from .models import ChangeLog, Comparison


class ComparisonSerializer(serializers.ModelSerializer):
    snapshot_a_detail = SnapshotSerializer(source='snapshot_a', read_only=True)
    snapshot_b_detail = SnapshotSerializer(source='snapshot_b', read_only=True)

    class Meta:
        model = Comparison
        fields = (
            'id',
            'snapshot_a',
            'snapshot_b',
            'snapshot_a_detail',
            'snapshot_b_detail',
            'comparison_type',
            'diff_result',
            'generated_report',
            'is_saved',
            'created_at',
        )


class ChangeLogSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)
    path = serializers.CharField(source='tracked_path.path', read_only=True)

    class Meta:
        model = ChangeLog
        fields = (
            'id',
            'website',
            'tracked_path',
            'domain',
            'path',
            'previous_snapshot',
            'current_snapshot',
            'change_type',
            'change_summary',
            'change_percentage',
            'diff_details',
            'ai_report',
            'detected_at',
        )
