from django.db import models
from websites.models import TrackedPath, Website


class PerformanceReport(models.Model):
    website = models.ForeignKey(
        Website, on_delete=models.CASCADE, related_name='performance_reports'
    )
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.SET_NULL, null=True, blank=True, related_name='performance_reports'
    )
    url = models.URLField(max_length=2048)
    mobile_score = models.IntegerField(null=True, blank=True)
    desktop_score = models.IntegerField(null=True, blank=True)
    accessibility_score = models.IntegerField(null=True, blank=True)
    best_practices_score = models.IntegerField(null=True, blank=True)
    seo_score = models.IntegerField(null=True, blank=True)

    mobile_data = models.JSONField(default=dict, blank=True)
    desktop_data = models.JSONField(default=dict, blank=True)
    lighthouse_data = models.JSONField(default=dict, blank=True)
    crux_data = models.JSONField(default=dict, blank=True)
    network_waterfall = models.JSONField(default=list, blank=True)
    browser_diagnostics = models.JSONField(default=dict, blank=True)

    measured_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-measured_at']
        indexes = [
            models.Index(fields=['website', '-measured_at']),
            models.Index(fields=['tracked_path', '-measured_at']),
        ]
