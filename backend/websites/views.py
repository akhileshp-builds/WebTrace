from django.db.models import Count, Max, Min, Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from archives.services.archive_service import get_external_archive_links, persist_archive_snapshots, query_all_archive_providers
from security.url_security_service import URLSecurityError
from snapshots.capture_service import capture_page_snapshot, check_live_url_metadata
from snapshots.models import Snapshot
from snapshots.serializers import SnapshotSerializer
from .models import CompetitorGroup, FavoriteWebsite, SearchHistory, TrackedPath, Website
from .serializers import (
    CompetitorGroupSerializer,
    SearchHistorySerializer,
    TrackedPathSerializer,
    WebsiteSerializer,
)
from .services import discover_inner_pages, search_and_sync_website


class WebsiteSearchView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_url = request.data.get('url', '')
        try:
            result = search_and_sync_website(raw_url, user=request.user)
        except URLSecurityError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        website = result['website']
        selected_path = result['selected_path']

        snapshots_qs = Snapshot.objects.filter(tracked_path=selected_path).order_by('-captured_at')[:150]
        paths_qs = (
            TrackedPath.objects.filter(website=website)
            .annotate(
                snapshot_count=Count('snapshots'),
                webtrace_count=Count('snapshots', filter=Q(snapshots__provider='webtrace')),
                first_capture=Min('snapshots__captured_at'),
                latest_capture=Max('snapshots__captured_at'),
            )
            .order_by('-is_homepage', '-snapshot_count', 'path')
        )

        return Response({
            'website': WebsiteSerializer(website, context={'request': request}).data,
            'selected_path': TrackedPathSerializer(selected_path).data,
            'is_homepage_search': result['is_homepage_search'],
            'live_info': result['live_info'],
            'provider_statuses': result['provider_statuses'],
            'external_links': result['external_links'],
            'snapshots': SnapshotSerializer(snapshots_qs, many=True, context={'request': request}).data,
            'pages': TrackedPathSerializer(paths_qs, many=True).data,
        })


class WebsiteListView(generics.ListAPIView):
    serializer_class = WebsiteSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Website.objects.all()
        if self.request.query_params.get('mine') == 'true' and self.request.user.is_authenticated:
            qs = qs.filter(
                Q(owner=self.request.user)
                | Q(monitoring_configs__user=self.request.user)
                | Q(favorited_by__user=self.request.user)
            ).distinct()
        return qs


class WebsiteDetailView(generics.RetrieveDestroyAPIView):
    queryset = Website.objects.all()
    serializer_class = WebsiteSerializer
    permission_classes = [permissions.AllowAny]

    def destroy(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
        website = self.get_object()
        if website.owner and website.owner != request.user and not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)


class WebsitePagesView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        website = Website.objects.filter(pk=pk).first()
        if not website:
            return Response({'detail': 'Website not found.'}, status=status.HTTP_404_NOT_FOUND)

        filter_mode = request.query_params.get('filter', 'all')
        q = (request.query_params.get('q') or '').strip()

        paths_qs = TrackedPath.objects.filter(website=website).annotate(
            snapshot_count=Count('snapshots'),
            webtrace_count=Count('snapshots', filter=Q(snapshots__provider='webtrace')),
            first_capture=Min('snapshots__captured_at'),
            latest_capture=Max('snapshots__captured_at'),
        )

        if q:
            paths_qs = paths_qs.filter(Q(path__icontains=q) | Q(page_title__icontains=q))
        if filter_mode == 'with_archives':
            paths_qs = paths_qs.filter(snapshot_count__gt=0)
        elif filter_mode == 'without_archives':
            paths_qs = paths_qs.filter(snapshot_count=0)
        elif filter_mode == 'monitored':
            paths_qs = paths_qs.filter(is_monitored=True)
        elif filter_mode == 'recent':
            paths_qs = paths_qs.order_by('-first_discovered_at')

        if filter_mode != 'recent':
            paths_qs = paths_qs.order_by('-is_homepage', '-snapshot_count', 'path')

        return Response({
            'website_id': website.id,
            'domain': website.normalized_domain,
            'pages': TrackedPathSerializer(paths_qs, many=True).data,
        })


class DiscoverPagesView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        website = Website.objects.filter(pk=pk).first()
        if not website:
            return Response({'detail': 'Website not found.'}, status=status.HTTP_404_NOT_FOUND)

        discovery = discover_inner_pages(website)
        paths_qs = (
            TrackedPath.objects.filter(website=website)
            .annotate(
                snapshot_count=Count('snapshots'),
                webtrace_count=Count('snapshots', filter=Q(snapshots__provider='webtrace')),
                first_capture=Min('snapshots__captured_at'),
                latest_capture=Max('snapshots__captured_at'),
            )
            .order_by('-is_homepage', '-snapshot_count', 'path')
        )
        return Response({
            'created_count': discovery['created_count'],
            'source_summary': discovery['source_summary'],
            'pages': TrackedPathSerializer(paths_qs, many=True).data,
        })


class PageHistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, page_id):
        tracked_path = TrackedPath.objects.select_related('website').filter(pk=page_id).first()
        if not tracked_path:
            return Response({'detail': 'Page not found.'}, status=status.HTTP_404_NOT_FOUND)

        refresh = request.query_params.get('refresh') == 'true'
        provider_statuses = {}

        # Query external archives if this page has no historical snapshots yet or refresh=true
        has_external = Snapshot.objects.filter(
            tracked_path=tracked_path, snapshot_type='historical_archive'
        ).exists()
        if refresh or not has_external:
            archive_info = query_all_archive_providers(tracked_path.normalized_url)
            provider_statuses = archive_info['provider_statuses']
            persist_archive_snapshots(tracked_path.website, tracked_path, archive_info['snapshots'])

        qs = Snapshot.objects.filter(tracked_path=tracked_path)
        provider_filter = request.query_params.get('provider')
        if provider_filter and provider_filter != 'all':
            qs = qs.filter(provider=provider_filter)

        snap_type = request.query_params.get('snapshot_type')
        if snap_type and snap_type != 'all':
            qs = qs.filter(snapshot_type=snap_type)

        date_filter = request.query_params.get('date')
        if date_filter:
            qs = qs.filter(capture_date=date_filter)

        sort_param = request.query_params.get('sort', 'newest')
        if sort_param == 'oldest':
            qs = qs.order_by('captured_at')
        elif sort_param == 'provider':
            qs = qs.order_by('provider', '-captured_at')
        else:
            qs = qs.order_by('-captured_at')

        snapshots = qs[:300]
        live_info = check_live_url_metadata(tracked_path.normalized_url) if refresh else None

        return Response({
            'page': TrackedPathSerializer(tracked_path).data,
            'website': WebsiteSerializer(tracked_path.website, context={'request': request}).data,
            'provider_statuses': provider_statuses,
            'external_links': get_external_archive_links(tracked_path.normalized_url),
            'live_info': live_info,
            'snapshots': SnapshotSerializer(snapshots, many=True, context={'request': request}).data,
        })


class CapturePageNowView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, page_id):
        tracked_path = TrackedPath.objects.select_related('website').filter(pk=page_id).first()
        if not tracked_path:
            return Response({'detail': 'Page not found.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user if request.user.is_authenticated else None
        snapshot_type = request.data.get('snapshot_type', 'webtrace_capture')
        if snapshot_type not in ('webtrace_capture', 'current_live'):
            snapshot_type = 'webtrace_capture'

        snap = capture_page_snapshot(
            website=tracked_path.website,
            tracked_path=tracked_path,
            user=user,
            snapshot_type=snapshot_type,
        )

        # Create notification if user is authenticated
        if user:
            from notifications.models import Notification
            if snap.capture_status in ('success', 'partial'):
                Notification.objects.create(
                    user=user,
                    notification_type='capture_completed',
                    title=f'Capture completed for {tracked_path.website.normalized_domain}',
                    message=f'Captured {tracked_path.path} (HTTP {snap.status_code or "N/A"}).',
                    related_website=tracked_path.website,
                    related_snapshot=snap,
                    link_url=f'/snapshots/{snap.id}',
                )
            else:
                Notification.objects.create(
                    user=user,
                    notification_type='capture_failed',
                    title=f'Capture issue for {tracked_path.website.normalized_domain}',
                    message=snap.failure_reason or 'Capture could not complete.',
                    related_website=tracked_path.website,
                    related_snapshot=snap,
                    link_url=f'/explore/{tracked_path.website.id}',
                )

        return Response(
            SnapshotSerializer(snap, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class RecentSearchesView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            qs = SearchHistory.objects.filter(user=request.user).select_related('website', 'tracked_path')[:12]
        else:
            qs = SearchHistory.objects.filter(user__isnull=True).select_related('website', 'tracked_path')[:12]
        return Response({'searches': SearchHistorySerializer(qs, many=True).data})


class ToggleFavoriteWebsiteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        website = Website.objects.filter(pk=pk).first()
        if not website:
            return Response({'detail': 'Website not found.'}, status=status.HTTP_404_NOT_FOUND)
        fav = FavoriteWebsite.objects.filter(user=request.user, website=website).first()
        if fav:
            fav.delete()
            return Response({'favorited': False})
        FavoriteWebsite.objects.create(user=request.user, website=website)
        return Response({'favorited': True}, status=status.HTTP_201_CREATED)


class CompetitorGroupListCreateView(generics.ListCreateAPIView):
    serializer_class = CompetitorGroupSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompetitorGroup.objects.filter(user=self.request.user).prefetch_related('websites')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CompetitorGroupDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CompetitorGroupSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CompetitorGroup.objects.filter(user=self.request.user).prefetch_related('websites')
