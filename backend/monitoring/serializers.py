from rest_framework import serializers
from snapshots.models import Snapshot
from .models import MonitoringConfiguration


class MonitoringConfigurationSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)
    path = serializers.CharField(source='tracked_path.path', read_only=True)
    normalized_url = serializers.CharField(source='tracked_path.normalized_url', read_only=True)
    latest_snapshot_id = serializers.SerializerMethodField()

    class Meta:
        model = MonitoringConfiguration
        fields = (
            'id',
            'website',
            'tracked_path',
            'domain',
            'path',
            'normalized_url',
            'frequency',
            'custom_interval',
            'is_active',
            'ai_analysis_enabled',
            'notify_on_change',
            'notify_on_failure',
            'last_checked_at',
            'next_check_at',
            'last_status',
            'consecutive_failures',
            'latest_snapshot_id',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('last_checked_at', 'next_check_at', 'last_status', 'consecutive_failures')

    def get_latest_snapshot_id(self, obj):
        return (
            Snapshot.objects.filter(tracked_path=obj.tracked_path, provider='webtrace')
            .order_by('-captured_at')
            .values_list('id', flat=True)
            .first()
        )
