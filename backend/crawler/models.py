from django.db import models
from websites.models import Website


class CrawlJob(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='crawl_jobs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    max_pages = models.PositiveIntegerField(default=15)
    pages_crawled = models.PositiveIntegerField(default=0)
    results = models.JSONField(default=list, blank=True)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class MobileCheckReport(models.Model):
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='mobile_reports')
    url = models.URLField(max_length=2048)
    desktop_screenshot = models.FileField(upload_to='mobile_checks/%Y/%m/', null=True, blank=True)
    mobile_screenshot = models.FileField(upload_to='mobile_checks/%Y/%m/', null=True, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    measured_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-measured_at']
