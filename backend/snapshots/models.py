from django.contrib.auth.models import User
from django.db import models
from websites.models import TrackedPath, Website


class Snapshot(models.Model):
    PROVIDER_CHOICES = [
        ('wayback', 'Wayback Machine'),
        ('arquivo', 'Arquivo.pt'),
        ('commoncrawl', 'Common Crawl'),
        ('webtrace', 'WebTrace Engine'),
    ]

    SNAPSHOT_TYPE_CHOICES = [
        ('historical_archive', 'Historical Archive'),
        ('webtrace_capture', 'WebTrace Capture'),
        ('current_live', 'Current Live'),
    ]

    AVAILABILITY_CHOICES = [
        ('available', 'Available'),
        ('partially_available', 'Partially Available'),
        ('metadata_only', 'Metadata Only'),
        ('unavailable', 'Unavailable'),
    ]

    CAPTURE_STATUS_CHOICES = [
        ('success', 'Success'),
        ('partial', 'Partial'),
        ('failed', 'Failed'),
        ('blocked', 'Blocked'),
    ]

    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='snapshots')
    tracked_path = models.ForeignKey(TrackedPath, on_delete=models.CASCADE, related_name='snapshots')
    provider = models.CharField(max_length=32, choices=PROVIDER_CHOICES, db_index=True)
    snapshot_type = models.CharField(max_length=32, choices=SNAPSHOT_TYPE_CHOICES, db_index=True)
    original_url = models.URLField(max_length=2048)
    normalized_url = models.URLField(max_length=2048, blank=True, default='')
    archived_url = models.URLField(max_length=2048, blank=True, default='')
    captured_at = models.DateTimeField(db_index=True)
    capture_date = models.DateField(db_index=True)
    timestamp = models.CharField(max_length=32, blank=True, default='', db_index=True)
    status_code = models.IntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=128, blank=True, default='text/html')
    digest = models.CharField(max_length=128, blank=True, default='')

    screenshot = models.FileField(upload_to='screenshots/%Y/%m/', null=True, blank=True)
    html_file = models.FileField(upload_to='html_snapshots/%Y/%m/', null=True, blank=True)
    extracted_text = models.TextField(blank=True, default='')
    page_metadata = models.JSONField(default=dict, blank=True)

    availability_status = models.CharField(
        max_length=32, choices=AVAILABILITY_CHOICES, default='available'
    )
    capture_status = models.CharField(
        max_length=32, choices=CAPTURE_STATUS_CHOICES, default='success'
    )
    failure_reason = models.TextField(blank=True, default='')
    previous_snapshot = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='next_snapshots'
    )
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='captured_snapshots'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-captured_at']
        indexes = [
            models.Index(fields=['tracked_path', '-captured_at']),
            models.Index(fields=['website', 'provider', '-captured_at']),
            models.Index(fields=['tracked_path', 'capture_date']),
            models.Index(fields=['provider', 'timestamp', 'tracked_path']),
        ]

    def __str__(self):
        return f'{self.provider} | {self.tracked_path} @ {self.captured_at:%Y-%m-%d %H:%M}'


class SavedSnapshot(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_snapshots')
    snapshot = models.ForeignKey(Snapshot, on_delete=models.CASCADE, related_name='saved_by')
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'snapshot')
        ordering = ['-created_at']
