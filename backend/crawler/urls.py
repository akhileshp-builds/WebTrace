from django.urls import path
from .views import (
    CrawlerDetailView,
    CrawlerLatestView,
    CrawlerStartView,
    MobileAnalyzeView,
    MobileLatestView,
)

urlpatterns = [
    path('start/', CrawlerStartView.as_view(), name='crawler-start'),
    path('latest/', CrawlerLatestView.as_view(), name='crawler-latest'),
    path('mobile-analyze/', MobileAnalyzeView.as_view(), name='crawler-mobile-analyze'),
    path('mobile-latest/', MobileLatestView.as_view(), name='crawler-mobile-latest'),
    path('<int:pk>/', CrawlerDetailView.as_view(), name='crawler-detail'),
]
