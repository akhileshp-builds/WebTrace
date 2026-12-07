from django.db.models import Count
from django.db.models.functions import TruncMonth, TruncYear
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from comparisons.models import ChangeLog, Comparison
from monitoring.models import MonitoringConfiguration
from snapshots.models import SavedSnapshot, Snapshot
from websites.models import TrackedPath, Website


class WebsiteAnalyticsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, website_id):
        website = Website.objects.filter(pk=website_id).first()
        if not website:
            return Response({'detail': 'Website not found.'}, status=status.HTTP_404_NOT_FOUND)

        snaps = Snapshot.objects.filter(website=website)
        page_id = request.query_params.get('page_id')
        if page_id:
            snaps = snaps.filter(tracked_path_id=page_id)

        by_year = (
            snaps.annotate(year=TruncYear('captured_at'))
            .values('year')
            .annotate(count=Count('id'))
            .order_by('year')
        )
        by_month = (
            snaps.annotate(month=TruncMonth('captured_at'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('month')
        )
        by_provider = (
            snaps.values('provider')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        changes_qs = ChangeLog.objects.filter(website=website)
        if page_id:
            changes_qs = changes_qs.filter(tracked_path_id=page_id)

        changes_by_month = (
            changes_qs.annotate(month=TruncMonth('detected_at'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('month')
        )

        screenshot_gallery = (
            snaps.exclude(screenshot='')
            .exclude(screenshot__isnull=True)
            .order_by('-captured_at')[:12]
        )

        return Response({
            'snapshots_per_year': [
                {'year': row['year'].strftime('%Y'), 'count': row['count']}
                for row in by_year if row['year']
            ],
            'snapshots_per_month': [
                {'month': row['month'].strftime('%Y-%m'), 'count': row['count']}
                for row in by_month if row['month']
            ][-24:],
            'provider_distribution': [
                {'provider': row['provider'], 'count': row['count']}
                for row in by_provider
            ],
            'changes_over_time': [
                {'month': row['month'].strftime('%Y-%m'), 'count': row['count']}
                for row in changes_by_month if row['month']
            ],
            'monitored_pages_count': TrackedPath.objects.filter(website=website, is_monitored=True).count(),
            'total_pages_count': TrackedPath.objects.filter(website=website).count(),
            'screenshot_gallery': [
                {
                    'id': s.id,
                    'captured_at': s.captured_at,
                    'path': s.tracked_path.path,
                    'screenshot_url': request.build_absolute_uri(s.screenshot.url),
                    'status_code': s.status_code,
                }
                for s in screenshot_gallery
            ],
        })


class UserDashboardAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        monitors = MonitoringConfiguration.objects.filter(user=user)
        website_ids = list(monitors.values_list('website_id', flat=True).distinct())

        snapshots_captured = Snapshot.objects.filter(created_by=user).count()
        changes_detected = ChangeLog.objects.filter(website_id__in=website_ids).count()
        saved_count = SavedSnapshot.objects.filter(user=user).count()
        comparisons_count = Comparison.objects.filter(user=user).count()

        activity_by_month = (
            Snapshot.objects.filter(created_by=user)
            .annotate(month=TruncMonth('captured_at'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('month')
        )

        return Response({
            'websites_tracked': len(website_ids),
            'inner_pages_tracked': monitors.count(),
            'active_monitors': monitors.filter(is_active=True).count(),
            'snapshots_captured': snapshots_captured,
            'changes_detected': changes_detected,
            'saved_snapshots': saved_count,
            'comparisons_count': comparisons_count,
            'capture_activity': [
                {'month': row['month'].strftime('%Y-%m'), 'count': row['count']}
                for row in activity_by_month if row['month']
            ],
        })
