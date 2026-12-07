from rest_framework import serializers
from .models import (
    CannibalizationFinding,
    ContentAnalysis,
    ContentChangeLog,
    ContentQualityFinding,
    DuplicateContentFinding,
    ExtractedPageContent,
    KeywordFinding,
    PlagiarismFinding,
)


class ExtractedPageContentSerializer(serializers.ModelSerializer):
    path = serializers.CharField(source='tracked_path.path', read_only=True)
    url = serializers.CharField(source='tracked_path.normalized_url', read_only=True)

    class Meta:
        model = ExtractedPageContent
        fields = (
            'id', 'tracked_path', 'path', 'url', 'page_title', 'meta_description',
            'headings', 'word_count', 'content_hash', 'simhash',
            'internal_links_count', 'external_links_count', 'images_total',
            'images_missing_alt', 'canonical_url', 'robots_meta', 'structured_data',
            'published_at', 'modified_at', 'readability_metrics', 'quality_score',
            'extraction_status', 'extraction_error', 'extracted_at',
        )


class ExtractedPageDetailSerializer(ExtractedPageContentSerializer):
    class Meta(ExtractedPageContentSerializer.Meta):
        fields = ExtractedPageContentSerializer.Meta.fields + ('extracted_text', 'paragraphs')


class DuplicateContentFindingSerializer(serializers.ModelSerializer):
    page_a_path = serializers.CharField(source='page_a.path', read_only=True)
    page_a_url = serializers.CharField(source='page_a.normalized_url', read_only=True)
    page_b_path = serializers.CharField(source='page_b.path', read_only=True, default='')
    page_b_url = serializers.CharField(source='page_b.normalized_url', read_only=True, default='')

    class Meta:
        model = DuplicateContentFinding
        fields = (
            'id', 'page_a', 'page_a_path', 'page_a_url', 'page_b', 'page_b_path', 'page_b_url',
            'matching_text', 'matching_paragraphs_count', 'similarity_percentage',
            'detection_method', 'severity', 'suggested_action', 'created_at',
        )


class PlagiarismFindingSerializer(serializers.ModelSerializer):
    page_path = serializers.CharField(source='original_page.path', read_only=True)
    page_url = serializers.CharField(source='original_page.normalized_url', read_only=True)

    class Meta:
        model = PlagiarismFinding
        fields = (
            'id', 'original_page', 'page_path', 'page_url', 'source_url',
            'matched_text', 'similarity_percentage', 'match_type', 'provider',
            'verification_status', 'checked_at',
        )


class KeywordFindingSerializer(serializers.ModelSerializer):
    page_path = serializers.CharField(source='tracked_path.path', read_only=True)
    page_url = serializers.CharField(source='tracked_path.normalized_url', read_only=True)

    class Meta:
        model = KeywordFinding
        fields = (
            'id', 'tracked_path', 'page_path', 'page_url', 'keyword', 'frequency',
            'density', 'placements', 'keyword_type', 'priority', 'is_stuffed',
        )


class CannibalizationFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = CannibalizationFinding
        fields = ('id', 'keyword', 'competing_pages', 'overlap_percentage', 'topic_similarity', 'recommendation')


class ContentQualityFindingSerializer(serializers.ModelSerializer):
    page_path = serializers.CharField(source='tracked_path.path', read_only=True)
    page_url = serializers.CharField(source='tracked_path.normalized_url', read_only=True)

    class Meta:
        model = ContentQualityFinding
        fields = ('id', 'tracked_path', 'page_path', 'page_url', 'issue_type', 'category', 'description', 'severity', 'recommendation')


class ContentChangeLogSerializer(serializers.ModelSerializer):
    page_path = serializers.CharField(source='tracked_path.path', read_only=True)
    previous_date = serializers.DateTimeField(source='previous_snapshot.captured_at', read_only=True, default=None)
    current_date = serializers.DateTimeField(source='current_snapshot.captured_at', read_only=True)

    class Meta:
        model = ContentChangeLog
        fields = (
            'id', 'tracked_path', 'page_path', 'previous_snapshot', 'current_snapshot',
            'previous_date', 'current_date', 'change_type', 'previous_content',
            'current_content', 'change_details', 'created_at',
        )


class ContentAnalysisSerializer(serializers.ModelSerializer):
    domain = serializers.CharField(source='website.normalized_domain', read_only=True)
    extracted_pages = ExtractedPageContentSerializer(many=True, read_only=True)

    class Meta:
        model = ContentAnalysis
        fields = (
            'id', 'website', 'domain', 'analysis_status', 'analysis_type',
            'total_pages', 'analyzed_pages', 'progress_message', 'summary_metrics',
            'ai_recommendations', 'extracted_pages', 'started_at', 'completed_at', 'created_at',
        )
