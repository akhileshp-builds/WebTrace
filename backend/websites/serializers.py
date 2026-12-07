from django.db.models import Count, Max, Min
from rest_framework import serializers
from snapshots.models import Snapshot
from .models import CompetitorGroup, FavoriteWebsite, SearchHistory, TrackedPath, Website


class TrackedPathSerializer(serializers.ModelSerializer):
    snapshot_count = serializers.IntegerField(read_only=True, default=0)
    first_capture = serializers.DateTimeField(read_only=True, default=None)
    latest_capture = serializers.DateTimeField(read_only=True, default=None)
    webtrace_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = TrackedPath
        fields = (
            'id',
            'website',
            'path',
            'normalized_url',
            'page_title',
            'discovery_source',
            'is_homepage',
            'is_monitored',
            'first_discovered_at',
            'last_checked_at',
            'snapshot_count',
            'webtrace_count',
            'first_capture',
            'latest_capture',
        )


class WebsiteSerializer(serializers.ModelSerializer):
    total_snapshots = serializers.SerializerMethodField()
    historical_snapshots = serializers.SerializerMethodField()
    webtrace_captures = serializers.SerializerMethodField()
    total_pages = serializers.SerializerMethodField()
    first_capture = serializers.SerializerMethodField()
    latest_capture = serializers.SerializerMethodField()
    provider_count = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Website
        fields = (
            'id',
            'domain',
            'normalized_domain',
            'original_url',
            'title',
            'favicon_url',
            'live_status_code',
            'live_checked_at',
            'total_snapshots',
            'historical_snapshots',
            'webtrace_captures',
            'total_pages',
            'first_capture',
            'latest_capture',
            'provider_count',
            'is_favorite',
            'created_at',
            'updated_at',
        )

    def _stats(self, obj):
        if not hasattr(obj, '_cached_stats'):
            agg = Snapshot.objects.filter(website=obj).aggregate(
                total=Count('id'),
                first=Min('captured_at'),
                latest=Max('captured_at'),
                providers=Count('provider', distinct=True),
            )
            wt = Snapshot.objects.filter(website=obj, provider='webtrace').count()
            obj._cached_stats = {
                'total': agg['total'] or 0,
                'first': agg['first'],
                'latest': agg['latest'],
                'providers': agg['providers'] or 0,
                'webtrace': wt,
            }
        return obj._cached_stats

    def get_total_snapshots(self, obj):
        return self._stats(obj)['total']

    def get_historical_snapshots(self, obj):
        s = self._stats(obj)
        return max(0, s['total'] - s['webtrace'])

    def get_webtrace_captures(self, obj):
        return self._stats(obj)['webtrace']

    def get_total_pages(self, obj):
        return obj.tracked_paths.count()

    def get_first_capture(self, obj):
        return self._stats(obj)['first']

    def get_latest_capture(self, obj):
        return self._stats(obj)['latest']

    def get_provider_count(self, obj):
        return self._stats(obj)['providers']

    def get_is_favorite(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return FavoriteWebsite.objects.filter(user=request.user, website=obj).exists()
        return False


class SearchHistorySerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)
    website_id = serializers.IntegerField(source='website.id', read_only=True)
    tracked_path_id = serializers.IntegerField(source='tracked_path.id', read_only=True)

    class Meta:
        model = SearchHistory
        fields = ('id', 'query', 'normalized_url', 'domain', 'website_id', 'tracked_path_id', 'created_at')


class CompetitorGroupSerializer(serializers.ModelSerializer):
    websites_detail = WebsiteSerializer(source='websites', many=True, read_only=True)
    website_ids = serializers.PrimaryKeyRelatedField(
        source='websites', queryset=Website.objects.all(), many=True, write_only=True, required=False
    )

    class Meta:
        model = CompetitorGroup
        fields = ('id', 'name', 'description', 'websites_detail', 'website_ids', 'created_at', 'updated_at')
