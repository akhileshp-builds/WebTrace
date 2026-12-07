from django.db import models
from websites.models import TrackedPath, Website


class SEOReport(models.Model):
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='seo_reports')
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.SET_NULL, null=True, blank=True, related_name='seo_reports'
    )
    url = models.URLField(max_length=2048)
    overall_score = models.IntegerField(null=True, blank=True)
    geo_aeo_score = models.IntegerField(null=True, blank=True)
    audit_results = models.JSONField(default=dict, blank=True)
    structured_data = models.JSONField(default=dict, blank=True)
    geo_aeo_results = models.JSONField(default=dict, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    measured_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-measured_at']
        indexes = [
            models.Index(fields=['website', '-measured_at']),
        ]
