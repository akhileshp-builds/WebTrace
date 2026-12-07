from django.urls import path
from .views import (
    CapturePageNowView,
    CompetitorGroupDetailView,
    CompetitorGroupListCreateView,
    DiscoverPagesView,
    PageHistoryView,
    RecentSearchesView,
    ToggleFavoriteWebsiteView,
    WebsiteDetailView,
    WebsiteListView,
    WebsitePagesView,
    WebsiteSearchView,
)

urlpatterns = [
    path('search/', WebsiteSearchView.as_view(), name='website-search'),
    path('recent-searches/', RecentSearchesView.as_view(), name='recent-searches'),
    path('competitors/', CompetitorGroupListCreateView.as_view(), name='competitor-groups'),
    path('competitors/<int:pk>/', CompetitorGroupDetailView.as_view(), name='competitor-group-detail'),
    path('', WebsiteListView.as_view(), name='website-list'),
    path('<int:pk>/', WebsiteDetailView.as_view(), name='website-detail'),
    path('<int:pk>/favorite/', ToggleFavoriteWebsiteView.as_view(), name='website-favorite'),
    path('<int:pk>/pages/', WebsitePagesView.as_view(), name='website-pages'),
    path('<int:pk>/discover-pages/', DiscoverPagesView.as_view(), name='website-discover-pages'),
    path('pages/<int:page_id>/history/', PageHistoryView.as_view(), name='page-history'),
    path('pages/<int:page_id>/capture/', CapturePageNowView.as_view(), name='page-capture'),
]
