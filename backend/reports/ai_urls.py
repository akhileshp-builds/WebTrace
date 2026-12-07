from django.urls import path
from .views import AIWebsiteAnalyzeView

urlpatterns = [
    path('analyze/', AIWebsiteAnalyzeView.as_view(), name='ai-website-analyze'),
]
