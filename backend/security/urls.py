from django.urls import path
from .views import SecurityAnalyzeView, SecurityLatestView

urlpatterns = [
    path('analyze/', SecurityAnalyzeView.as_view(), name='security-analyze'),
    path('latest/', SecurityLatestView.as_view(), name='security-latest'),
]
