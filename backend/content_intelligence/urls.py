from django.urls import path
from .views import (
    ContentAIRecommendationsView,
    ContentAnalysisCannibalizationView,
    ContentAnalysisDetailView,
    ContentAnalysisDuplicatesView,
    ContentAnalysisEvolutionView,
    ContentAnalysisKeywordsView,
    ContentAnalysisListView,
    ContentAnalysisPlagiarismView,
    ContentAnalysisProgressView,
    ContentAnalysisQualityView,
    ContentAnalyzeView,
    ContentExportView,
    ExtractedPageDetailView,
    PageContentHistoryView,
)

urlpatterns = [
    path('analyze/', ContentAnalyzeView.as_view(), name='content-analyze'),
    path('analyses/', ContentAnalysisListView.as_view(), name='content-analysis-list'),
    path('analyses/<int:pk>/', ContentAnalysisDetailView.as_view(), name='content-analysis-detail'),
    path('analyses/<int:pk>/progress/', ContentAnalysisProgressView.as_view(), name='content-analysis-progress'),
    path('analyses/<int:pk>/duplicates/', ContentAnalysisDuplicatesView.as_view(), name='content-analysis-duplicates'),
    path('analyses/<int:pk>/plagiarism/', ContentAnalysisPlagiarismView.as_view(), name='content-analysis-plagiarism'),
    path('analyses/<int:pk>/keywords/', ContentAnalysisKeywordsView.as_view(), name='content-analysis-keywords'),
    path('analyses/<int:pk>/cannibalization/', ContentAnalysisCannibalizationView.as_view(), name='content-analysis-cannibalization'),
    path('analyses/<int:pk>/quality/', ContentAnalysisQualityView.as_view(), name='content-analysis-quality'),
    path('analyses/<int:pk>/evolution/', ContentAnalysisEvolutionView.as_view(), name='content-analysis-evolution'),
    path('analyses/<int:pk>/ai-recommendations/', ContentAIRecommendationsView.as_view(), name='content-analysis-ai'),
    path('pages/<int:page_id>/', ExtractedPageDetailView.as_view(), name='content-page-detail'),
    path('pages/<int:page_id>/history/', PageContentHistoryView.as_view(), name='content-page-history'),
    path('export/', ContentExportView.as_view(), name='content-export'),
]
