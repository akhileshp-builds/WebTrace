from rest_framework import serializers
from .models import SecurityReport


class SecurityReportSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = SecurityReport
        fields = (
            'id',
            'website',
            'domain',
            'url',
            'score',
            'security_headers',
            'tls_data',
            'dns_data',
            'cookie_audit',
            'audit_results',
            'measured_at',
        )
