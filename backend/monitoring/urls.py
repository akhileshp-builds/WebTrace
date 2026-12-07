from django.urls import path
from .views import (
    MonitoringDetailView,
    MonitoringListCreateView,
    MonitoringRunNowView,
    MonitoringSummaryView,
)

urlpatterns = [
    path('', MonitoringListCreateView.as_view(), name='monitoring-list-create'),
    path('summary/', MonitoringSummaryView.as_view(), name='monitoring-summary'),
    path('<int:pk>/', MonitoringDetailView.as_view(), name='monitoring-detail'),
    path('<int:pk>/run-now/', MonitoringRunNowView.as_view(), name='monitoring-run-now'),
]
