from django.contrib.auth.models import User
from django.db import models
from snapshots.models import Snapshot
from websites.models import TrackedPath, Website


class ContentAnalysis(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    TYPE_CHOICES = [
        ('full_site', 'Entire Website'),
        ('selected_pages', 'Selected Pages'),
        ('single_page', 'Single Page'),
    ]

    website = models.ForeignKey(
        Website, on_delete=models.CASCADE, related_name='content_analyses'
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='content_analyses'
    )
    analysis_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    analysis_type = models.CharField(max_length=24, choices=TYPE_CHOICES, default='full_site')
    total_pages = models.PositiveIntegerField(default=0)
    analyzed_pages = models.PositiveIntegerField(default=0)
    progress_message = models.CharField(max_length=255, blank=True, default='Queued')
    summary_metrics = models.JSONField(default=dict, blank=True)
    ai_recommendations = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['website', '-created_at']),
            models.Index(fields=['user', '-created_at']),
        ]


class ExtractedPageContent(models.Model):
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('partial', 'Partial'),
        ('blocked', 'Blocked'),
        ('failed', 'Failed'),
    ]

    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='extracted_contents'
    )
    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='extracted_pages'
    )
    page_title = models.CharField(max_length=500, blank=True, default='')
    meta_description = models.TextField(blank=True, default='')
    headings = models.JSONField(default=dict, blank=True)
    extracted_text = models.TextField(blank=True, default='')
    paragraphs = models.JSONField(default=list, blank=True)
    word_count = models.PositiveIntegerField(default=0)
    content_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)
    simhash = models.CharField(max_length=32, blank=True, default='')
    internal_links_count = models.PositiveIntegerField(default=0)
    external_links_count = models.PositiveIntegerField(default=0)
    images_total = models.PositiveIntegerField(default=0)
    images_missing_alt = models.PositiveIntegerField(default=0)
    canonical_url = models.URLField(max_length=2048, blank=True, default='')
    robots_meta = models.CharField(max_length=255, blank=True, default='')
    structured_data = models.JSONField(default=list, blank=True)
    published_at = models.CharField(max_length=64, blank=True, default='')
    modified_at = models.CharField(max_length=64, blank=True, default='')
    readability_metrics = models.JSONField(default=dict, blank=True)
    quality_score = models.IntegerField(null=True, blank=True)
    extraction_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    extraction_error = models.TextField(blank=True, default='')
    extracted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['tracked_path__path']
        unique_together = ('content_analysis', 'tracked_path')
        indexes = [
            models.Index(fields=['content_analysis', 'content_hash']),
        ]


class DuplicateContentFinding(models.Model):
    SEVERITY_CHOICES = [('high', 'High'), ('medium', 'Medium'), ('low', 'Low')]

    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='duplicate_findings'
    )
    page_a = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='duplicate_findings_as_a'
    )
    page_b = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, null=True, blank=True, related_name='duplicate_findings_as_b'
    )
    matching_text = models.TextField(blank=True, default='')
    matching_paragraphs_count = models.PositiveIntegerField(default=0)
    similarity_percentage = models.FloatField(default=0.0)
    detection_method = models.CharField(max_length=48, db_index=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default='medium')
    suggested_action = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-similarity_percentage', '-created_at']


class PlagiarismFinding(models.Model):
    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='plagiarism_findings'
    )
    original_page = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='plagiarism_findings'
    )
    source_url = models.URLField(max_length=2048, blank=True, default='')
    matched_text = models.TextField(blank=True, default='')
    similarity_percentage = models.FloatField(default=0.0)
    match_type = models.CharField(max_length=32, default='Unable to Verify')
    provider = models.CharField(max_length=64, blank=True, default='none')
    verification_status = models.TextField(blank=True, default='unconfigured')
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-similarity_percentage', '-checked_at']


class KeywordFinding(models.Model):
    TYPE_CHOICES = [
        ('primary', 'Primary'),
        ('secondary', 'Secondary'),
        ('long_tail', 'Long-Tail'),
    ]

    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='keyword_findings'
    )
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='keyword_findings'
    )
    keyword = models.CharField(max_length=200, db_index=True)
    frequency = models.PositiveIntegerField(default=0)
    density = models.FloatField(default=0.0)
    placements = models.JSONField(default=list, blank=True)
    keyword_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='secondary')
    priority = models.CharField(max_length=16, default='Medium')
    is_stuffed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-frequency']
        indexes = [
            models.Index(fields=['content_analysis', 'keyword']),
        ]


class CannibalizationFinding(models.Model):
    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='cannibalization_findings'
    )
    keyword = models.CharField(max_length=200)
    competing_pages = models.JSONField(default=list, blank=True)
    overlap_percentage = models.FloatField(default=0.0)
    topic_similarity = models.FloatField(default=0.0)
    recommendation = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-overlap_percentage']


class ContentQualityFinding(models.Model):
    SEVERITY_CHOICES = [('high', 'High'), ('medium', 'Medium'), ('low', 'Low')]

    content_analysis = models.ForeignKey(
        ContentAnalysis, on_delete=models.CASCADE, related_name='quality_findings'
    )
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='quality_findings'
    )
    issue_type = models.CharField(max_length=64)
    category = models.CharField(max_length=32, default='optimization')
    description = models.TextField()
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default='medium')
    recommendation = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['severity', 'issue_type']


class ContentChangeLog(models.Model):
    tracked_path = models.ForeignKey(
        TrackedPath, on_delete=models.CASCADE, related_name='content_changelogs'
    )
    previous_snapshot = models.ForeignKey(
        Snapshot, on_delete=models.SET_NULL, null=True, blank=True, related_name='prev_content_changelogs'
    )
    current_snapshot = models.ForeignKey(
        Snapshot, on_delete=models.CASCADE, related_name='curr_content_changelogs'
    )
    change_type = models.CharField(max_length=64)
    previous_content = models.TextField(blank=True, default='')
    current_content = models.TextField(blank=True, default='')
    change_details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
