from django.contrib.auth.models import User
from django.db import models
from snapshots.models import Snapshot
from websites.models import TrackedPath, Website


class ChangeLog(models.Model):
    CHANGE_TYPE_CHOICES = [
        ('content', 'Content Change'),
        ('design', 'Design / Visual Change'),
        ('structure', 'Structural / DOM Change'),
        ('major_redesign', 'Major Redesign'),
        ('minor_update', 'Minor Update'),
        ('initial', 'Initial Baseline'),
    ]

    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='changelogs')
    tracked_path = models.ForeignKey(TrackedPath, on_delete=models.CASCADE, related_name='changelogs')
    previous_snapshot = models.ForeignKey(
        Snapshot, on_delete=models.SET_NULL, null=True, blank=True, related_name='previous_changelogs'
    )
    current_snapshot = models.ForeignKey(
        Snapshot, on_delete=models.CASCADE, related_name='current_changelogs'
    )
    change_type = models.CharField(max_length=32, choices=CHANGE_TYPE_CHOICES, default='minor_update')
    change_summary = models.TextField(blank=True, default='')
    change_percentage = models.FloatField(default=0.0)
    diff_details = models.JSONField(default=dict, blank=True)
    ai_report = models.JSONField(default=dict, blank=True)
    detected_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['website', '-detected_at']),
            models.Index(fields=['tracked_path', '-detected_at']),
        ]


class Comparison(models.Model):
    COMPARISON_TYPE_CHOICES = [
        ('side_by_side', 'Side by Side'),
        ('slider', 'Drag Slider'),
        ('diff', 'Difference Report'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True, related_name='comparisons'
    )
    snapshot_a = models.ForeignKey(
        Snapshot, on_delete=models.CASCADE, related_name='comparisons_as_a'
    )
    snapshot_b = models.ForeignKey(
        Snapshot, on_delete=models.CASCADE, related_name='comparisons_as_b'
    )
    comparison_type = models.CharField(
        max_length=32, choices=COMPARISON_TYPE_CHOICES, default='side_by_side'
    )
    diff_result = models.JSONField(default=dict, blank=True)
    generated_report = models.JSONField(default=dict, blank=True)
    is_saved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
