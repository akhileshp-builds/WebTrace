from rest_framework import serializers
from .models import IntelligenceReport


class IntelligenceReportSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = IntelligenceReport
        fields = ('id', 'website', 'domain', 'share_token', 'summary_scores', 'ai_report', 'created_at')
