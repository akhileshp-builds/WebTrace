from django.contrib.auth.models import User
from django.db import models


class Website(models.Model):
    owner = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='websites'
    )
    domain = models.CharField(max_length=255)
    normalized_domain = models.CharField(max_length=255, unique=True, db_index=True)
    original_url = models.URLField(max_length=2048)
    title = models.CharField(max_length=500, blank=True, default='')
    favicon_url = models.URLField(max_length=2048, blank=True, default='')
    live_status_code = models.IntegerField(null=True, blank=True)
    live_checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['normalized_domain']),
            models.Index(fields=['owner', '-updated_at']),
        ]

    def __str__(self):
        return self.normalized_domain


class TrackedPath(models.Model):
    DISCOVERY_CHOICES = [
        ('user_search', 'User Search'),
        ('wayback', 'Wayback Machine'),
        ('arquivo', 'Arquivo.pt'),
        ('commoncrawl', 'Common Crawl'),
        ('sitemap', 'Sitemap XML'),
        ('robots', 'Robots.txt'),
        ('playwright', 'Live Link Discovery'),
    ]

    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='tracked_paths')
    path = models.CharField(max_length=1500)
    normalized_url = models.URLField(max_length=2048, db_index=True)
    page_title = models.CharField(max_length=500, blank=True, default='')
    discovery_source = models.CharField(max_length=32, choices=DISCOVERY_CHOICES, default='user_search')
    is_homepage = models.BooleanField(default=False, db_index=True)
    is_monitored = models.BooleanField(default=False, db_index=True)
    first_discovered_at = models.DateTimeField(auto_now_add=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_homepage', 'path']
        unique_together = ('website', 'path')
        indexes = [
            models.Index(fields=['website', 'is_homepage']),
            models.Index(fields=['website', 'is_monitored']),
        ]

    def __str__(self):
        return f'{self.website.normalized_domain}{self.path}'


class SearchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='search_history')
    query = models.CharField(max_length=2048)
    normalized_url = models.URLField(max_length=2048)
    website = models.ForeignKey(Website, on_delete=models.SET_NULL, null=True, blank=True)
    tracked_path = models.ForeignKey(TrackedPath, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class FavoriteWebsite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorite_websites')
    website = models.ForeignKey(Website, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'website')
        ordering = ['-created_at']


class CompetitorGroup(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='competitor_groups')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    websites = models.ManyToManyField(Website, related_name='competitor_groups', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.user.username})'
