from django.urls import path
from .views import ReportExportView, ReportListView, WebsiteIntelligenceSummaryView

urlpatterns = [
    path('', ReportListView.as_view(), name='report-list'),
    path('intelligence/', WebsiteIntelligenceSummaryView.as_view(), name='report-intelligence'),
    path('export/', ReportExportView.as_view(), name='report-export'),
]
