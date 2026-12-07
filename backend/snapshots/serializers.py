from rest_framework import serializers
from .models import SavedSnapshot, Snapshot


class SnapshotSerializer(serializers.ModelSerializer):
    screenshot_url = serializers.SerializerMethodField()
    html_file_url = serializers.SerializerMethodField()
    path = serializers.CharField(source='tracked_path.path', read_only=True)
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)
    is_saved = serializers.SerializerMethodField()

    class Meta:
        model = Snapshot
        fields = (
            'id',
            'website',
            'tracked_path',
            'domain',
            'path',
            'provider',
            'snapshot_type',
            'original_url',
            'normalized_url',
            'archived_url',
            'captured_at',
            'capture_date',
            'timestamp',
            'status_code',
            'mime_type',
            'digest',
            'screenshot_url',
            'html_file_url',
            'page_metadata',
            'availability_status',
            'capture_status',
            'failure_reason',
            'previous_snapshot',
            'is_saved',
            'created_at',
        )

    def get_screenshot_url(self, obj):
        if obj.screenshot:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.screenshot.url) if request else obj.screenshot.url
        return None

    def get_html_file_url(self, obj):
        if obj.html_file:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.html_file.url) if request else obj.html_file.url
        return None

    def get_is_saved(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return SavedSnapshot.objects.filter(user=request.user, snapshot=obj).exists()
        return False


class SnapshotDetailSerializer(SnapshotSerializer):
    class Meta(SnapshotSerializer.Meta):
        fields = SnapshotSerializer.Meta.fields + ('extracted_text',)


class SavedSnapshotSerializer(serializers.ModelSerializer):
    snapshot = SnapshotSerializer(read_only=True)

    class Meta:
        model = SavedSnapshot
        fields = ('id', 'snapshot', 'notes', 'created_at')
