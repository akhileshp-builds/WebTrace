from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from comparisons.models import ChangeLog
from comparisons.serializers import ChangeLogSerializer
from notifications.models import Notification
from websites.models import TrackedPath
from .models import MonitoringConfiguration
from .serializers import MonitoringConfigurationSerializer
from .services import compute_next_check_at, run_monitoring_check


class MonitoringListCreateView(generics.ListCreateAPIView):
    serializer_class = MonitoringConfigurationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MonitoringConfiguration.objects.filter(user=self.request.user).select_related(
            'website', 'tracked_path'
        )

    def create(self, request, *args, **kwargs):
        tracked_path_id = request.data.get('tracked_path')
        frequency = request.data.get('frequency', 'daily')
        custom_interval = request.data.get('custom_interval')
        ai_enabled = bool(request.data.get('ai_analysis_enabled', True))

        tracked_path = TrackedPath.objects.select_related('website').filter(pk=tracked_path_id).first()
        if not tracked_path:
            return Response({'detail': 'Tracked page not found.'}, status=status.HTTP_404_NOT_FOUND)

        now = timezone.now()
        next_at = compute_next_check_at(frequency, custom_interval, now)

        config, created = MonitoringConfiguration.objects.update_or_create(
            user=request.user,
            tracked_path=tracked_path,
            defaults={
                'website': tracked_path.website,
                'frequency': frequency,
                'custom_interval': custom_interval,
                'is_active': True,
                'ai_analysis_enabled': ai_enabled,
                'next_check_at': next_at,
            },
        )
        tracked_path.is_monitored = True
        tracked_path.save(update_fields=['is_monitored'])

        Notification.objects.create(
            user=request.user,
            notification_type='monitoring_started',
            title=f'Monitoring started for {tracked_path.website.normalized_domain}{tracked_path.path}',
            message=f'Scheduled {frequency} checks.',
            related_website=tracked_path.website,
            link_url='/monitoring',
        )

        return Response(
            MonitoringConfigurationSerializer(config).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MonitoringDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = MonitoringConfigurationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MonitoringConfiguration.objects.filter(user=self.request.user).select_related(
            'website', 'tracked_path'
        )

    def perform_update(self, serializer):
        prev_active = self.get_object().is_active
        instance = serializer.save()
        if 'frequency' in serializer.validated_data or 'custom_interval' in serializer.validated_data:
            instance.next_check_at = compute_next_check_at(instance.frequency, instance.custom_interval)
            instance.save(update_fields=['next_check_at'])

        if prev_active and not instance.is_active:
            Notification.objects.create(
                user=self.request.user,
                notification_type='monitoring_paused',
                title=f'Monitoring paused: {instance.website.normalized_domain}{instance.tracked_path.path}',
                message='Existing historical snapshots remain preserved.',
                related_website=instance.website,
                link_url='/monitoring',
            )

        still_monitored = MonitoringConfiguration.objects.filter(
            tracked_path=instance.tracked_path, is_active=True
        ).exists()
        instance.tracked_path.is_monitored = still_monitored
        instance.tracked_path.save(update_fields=['is_monitored'])

    def perform_destroy(self, instance):
        tracked_path = instance.tracked_path
        instance.delete()
        still_monitored = MonitoringConfiguration.objects.filter(
            tracked_path=tracked_path, is_active=True
        ).exists()
        tracked_path.is_monitored = still_monitored
        tracked_path.save(update_fields=['is_monitored'])


class MonitoringRunNowView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        config = MonitoringConfiguration.objects.filter(pk=pk, user=request.user).first()
        if not config:
            return Response({'detail': 'Monitoring configuration not found.'}, status=status.HTTP_404_NOT_FOUND)
        result = run_monitoring_check(config.id)
        config.refresh_from_db()
        return Response({
            'result': result,
            'monitoring': MonitoringConfigurationSerializer(config).data,
        })


class MonitoringSummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        configs = MonitoringConfiguration.objects.filter(user=request.user).select_related('website', 'tracked_path')
        website_ids = list(configs.values_list('website_id', flat=True).distinct())
        recent_changes = ChangeLog.objects.filter(website_id__in=website_ids).select_related('website', 'tracked_path')[:15]

        return Response({
            'total_tracked_websites': len(website_ids),
            'total_tracked_pages': configs.count(),
            'active_jobs': configs.filter(is_active=True).count(),
            'failed_jobs': configs.filter(consecutive_failures__gt=0).count(),
            'recent_changes': ChangeLogSerializer(recent_changes, many=True).data,
        })
