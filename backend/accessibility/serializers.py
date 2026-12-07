from rest_framework import serializers
from .models import AccessibilityReport


class AccessibilityReportSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = AccessibilityReport
        fields = ('id', 'website', 'tracked_path', 'domain', 'url', 'score', 'audit_results', 'measured_at')
