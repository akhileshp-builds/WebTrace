from django.urls import path
from .views import AccessibilityAnalyzeView, AccessibilityLatestView

urlpatterns = [
    path('analyze/', AccessibilityAnalyzeView.as_view(), name='accessibility-analyze'),
    path('latest/', AccessibilityLatestView.as_view(), name='accessibility-latest'),
]
