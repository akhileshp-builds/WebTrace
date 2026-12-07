from django.urls import path
from .views import UserDashboardAnalyticsView, WebsiteAnalyticsView

urlpatterns = [
    path('dashboard/', UserDashboardAnalyticsView.as_view(), name='dashboard-analytics'),
    path('website/<int:website_id>/', WebsiteAnalyticsView.as_view(), name='website-analytics'),
]
