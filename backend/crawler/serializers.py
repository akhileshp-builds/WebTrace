from rest_framework import serializers
from .models import CrawlJob, MobileCheckReport


class CrawlJobSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)

    class Meta:
        model = CrawlJob
        fields = (
            'id',
            'website',
            'domain',
            'status',
            'max_pages',
            'pages_crawled',
            'results',
            'summary',
            'created_at',
            'completed_at',
        )


class MobileCheckReportSerializer(serializers.ModelSerializer):
    desktop_screenshot_url = serializers.SerializerMethodField()
    mobile_screenshot_url = serializers.SerializerMethodField()

    class Meta:
        model = MobileCheckReport
        fields = (
            'id',
            'website',
            'url',
            'desktop_screenshot_url',
            'mobile_screenshot_url',
            'metrics',
            'measured_at',
        )

    def get_desktop_screenshot_url(self, obj):
        if obj.desktop_screenshot:
            req = self.context.get('request')
            return req.build_absolute_uri(obj.desktop_screenshot.url) if req else obj.desktop_screenshot.url
        return None

    def get_mobile_screenshot_url(self, obj):
        if obj.mobile_screenshot:
            req = self.context.get('request')
            return req.build_absolute_uri(obj.mobile_screenshot.url) if req else obj.mobile_screenshot.url
        return None
