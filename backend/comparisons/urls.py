from django.urls import path
from .views import (
    ChangeLogListView,
    ComparisonAnalyzeView,
    ComparisonDetailView,
    ComparisonListCreateView,
)

urlpatterns = [
    path('', ComparisonListCreateView.as_view(), name='comparison-list-create'),
    path('changelogs/', ChangeLogListView.as_view(), name='changelog-list'),
    path('<int:pk>/', ComparisonDetailView.as_view(), name='comparison-detail'),
    path('<int:pk>/analyze/', ComparisonAnalyzeView.as_view(), name='comparison-analyze'),
]
