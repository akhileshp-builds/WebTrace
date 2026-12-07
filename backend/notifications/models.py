from django.contrib.auth.models import User
from django.db import models
from snapshots.models import Snapshot
from websites.models import Website


class Notification(models.Model):
    TYPE_CHOICES = [
        ('capture_completed', 'Capture Completed'),
        ('capture_failed', 'Capture Failed'),
        ('website_changed', 'Website Changed'),
        ('new_snapshot', 'New Snapshot Available'),
        ('monitoring_started', 'Monitoring Started'),
        ('monitoring_paused', 'Monitoring Paused'),
        ('monitoring_failed', 'Monitoring Failed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=32, choices=TYPE_CHOICES, db_index=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_website = models.ForeignKey(
        Website, on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications'
    )
    related_snapshot = models.ForeignKey(
        Snapshot, on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications'
    )
    link_url = models.CharField(max_length=500, blank=True, default='')
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', '-created_at']),
        ]
