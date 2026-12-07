from django.db import models
from websites.models import Website


class TechnologyProfile(models.Model):
    website = models.ForeignKey(
        Website, on_delete=models.CASCADE, related_name='technology_profiles'
    )
    url = models.URLField(max_length=2048)
    detected_technologies = models.JSONField(default=list, blank=True)
    domain_intelligence = models.JSONField(default=dict, blank=True)
    detected_cms = models.CharField(max_length=120, blank=True, default='')
    detected_framework = models.CharField(max_length=120, blank=True, default='')
    detected_analytics = models.JSONField(default=list, blank=True)
    detected_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['website', '-detected_at']),
        ]
