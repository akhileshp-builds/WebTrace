from rest_framework import serializers
from .models import PerformanceReport


class PerformanceReportSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = PerformanceReport
        fields = (
            'id',
            'website',
            'tracked_path',
            'domain',
            'url',
            'mobile_score',
            'desktop_score',
            'accessibility_score',
            'best_practices_score',
            'seo_score',
            'mobile_data',
            'desktop_data',
            'lighthouse_data',
            'crux_data',
            'network_waterfall',
            'browser_diagnostics',
            'measured_at',
        )
