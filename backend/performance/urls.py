from django.urls import path
from .views import PerformanceAnalyzeView, PerformanceDetailView, PerformanceLatestView

urlpatterns = [
    path('analyze/', PerformanceAnalyzeView.as_view(), name='performance-analyze'),
    path('latest/', PerformanceLatestView.as_view(), name='performance-latest'),
    path('<int:pk>/', PerformanceDetailView.as_view(), name='performance-detail'),
]
