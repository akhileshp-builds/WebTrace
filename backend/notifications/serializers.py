from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='related_website.normalized_domain', read_only=True, default='')

    class Meta:
        model = Notification
        fields = (
            'id',
            'notification_type',
            'title',
            'message',
            'related_website',
            'related_snapshot',
            'domain',
            'link_url',
            'is_read',
            'created_at',
        )
