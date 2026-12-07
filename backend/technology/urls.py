from django.urls import path
from .views import TechnologyDetectView, TechnologyLatestView

urlpatterns = [
    path('detect/', TechnologyDetectView.as_view(), name='technology-detect'),
    path('latest/', TechnologyLatestView.as_view(), name='technology-latest'),
]
