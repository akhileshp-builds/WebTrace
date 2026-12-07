import uuid
from django.contrib.auth.models import User
from django.db import models
from websites.models import Website


class IntelligenceReport(models.Model):
    website = models.ForeignKey(
        Website, on_delete=models.CASCADE, related_name='intelligence_reports'
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='intelligence_reports'
    )
    share_token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    summary_scores = models.JSONField(default=dict, blank=True)
    ai_report = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
