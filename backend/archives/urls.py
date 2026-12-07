from django.urls import path
from .views import (
    ArchiveHistoryView,
    ArchiveProvidersView,
    ArchiveSearchView,
    CommonCrawlWarcPreviewView,
)

urlpatterns = [
    path('search/', ArchiveSearchView.as_view(), name='archive-search'),
    path('providers/', ArchiveProvidersView.as_view(), name='archive-providers'),
    path('history/', ArchiveHistoryView.as_view(), name='archive-history'),
    path('commoncrawl-preview/', CommonCrawlWarcPreviewView.as_view(), name='commoncrawl-preview'),
]
