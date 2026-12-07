from django.contrib.auth.models import User
from django.db import models
from websites.models import TrackedPath, Website


class MonitoringConfiguration(models.Model):
    FREQUENCY_CHOICES = [
        ('hourly', 'Hourly'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('custom', 'Custom Interval'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='monitoring_configs')
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='monitoring_configs')
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='monitoring_configs'
    )
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='daily')
    custom_interval = models.PositiveIntegerField(
        null=True, blank=True, help_text='Custom interval in minutes when frequency is custom'
    )
    is_active = models.BooleanField(default=True, db_index=True)
    ai_analysis_enabled = models.BooleanField(default=True)
    notify_on_change = models.BooleanField(default=True)
    notify_on_failure = models.BooleanField(default=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    next_check_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_status = models.CharField(max_length=32, default='pending')
    consecutive_failures = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        unique_together = ('user', 'tracked_path')
        indexes = [
            models.Index(fields=['is_active', 'next_check_at']),
            models.Index(fields=['user', 'is_active']),
        ]

    def __str__(self):
        return f'Monitor({self.user.username}: {self.tracked_path} [{self.frequency}])'
