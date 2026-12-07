from rest_framework import serializers
from .models import SEOReport


class SEOReportSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = SEOReport
        fields = (
            'id',
            'website',
            'tracked_path',
            'domain',
            'url',
            'overall_score',
            'geo_aeo_score',
            'audit_results',
            'structured_data',
            'geo_aeo_results',
            'recommendations',
            'measured_at',
        )
