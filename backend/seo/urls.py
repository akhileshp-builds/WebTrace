from django.urls import path
from .views import SEOAnalyzeView, SEODetailView, SEOLatestView

urlpatterns = [
    path('analyze/', SEOAnalyzeView.as_view(), name='seo-analyze'),
    path('latest/', SEOLatestView.as_view(), name='seo-latest'),
    path('<int:pk>/', SEODetailView.as_view(), name='seo-detail'),
]
