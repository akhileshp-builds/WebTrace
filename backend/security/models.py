from django.db import models
from websites.models import Website


class SecurityReport(models.Model):
    website = models.ForeignKey(
        Website, on_delete=models.CASCADE, related_name='security_reports'
    )
    url = models.URLField(max_length=2048)
    score = models.IntegerField(null=True, blank=True)
    security_headers = models.JSONField(default=dict, blank=True)
    tls_data = models.JSONField(default=dict, blank=True)
    dns_data = models.JSONField(default=dict, blank=True)
    cookie_audit = models.JSONField(default=list, blank=True)
    audit_results = models.JSONField(default=dict, blank=True)
    measured_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-measured_at']
        indexes = [
            models.Index(fields=['website', '-measured_at']),
        ]
