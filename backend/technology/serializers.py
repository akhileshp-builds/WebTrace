from rest_framework import serializers
from .models import TechnologyProfile


class TechnologyProfileSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = TechnologyProfile
        fields = (
            'id',
            'website',
            'domain',
            'url',
            'detected_technologies',
            'domain_intelligence',
            'detected_cms',
            'detected_framework',
            'detected_analytics',
            'detected_at',
        )
