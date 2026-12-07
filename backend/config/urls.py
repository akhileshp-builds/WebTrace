from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    return JsonResponse({'status': 'ok', 'service': 'webtrace-api'})


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/auth/', include('accounts.urls')),
    path('api/websites/', include('websites.urls')),
    path('api/archives/', include('archives.urls')),
    path('api/snapshots/', include('snapshots.urls')),
    path('api/performance/', include('performance.urls')),
    path('api/seo/', include('seo.urls')),
    path('api/security/', include('security.urls')),
    path('api/technology/', include('technology.urls')),
    path('api/accessibility/', include('accessibility.urls')),
    path('api/crawler/', include('crawler.urls')),
    path('api/content/', include('content_intelligence.urls')),
    path('api/monitoring/', include('monitoring.urls')),
    path('api/comparisons/', include('comparisons.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/ai/', include('reports.ai_urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/analytics/', include('analytics.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
