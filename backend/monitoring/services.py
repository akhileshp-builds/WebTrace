from datetime import timedelta
from django.utils import timezone

from comparisons.gemini_service import generate_gemini_change_report
from comparisons.models import ChangeLog
from comparisons.services import compute_snapshot_diff
from notifications.models import Notification
from snapshots.capture_service import capture_page_snapshot
from .models import MonitoringConfiguration


def compute_next_check_at(frequency: str, custom_interval: int | None = None, from_dt=None):
    base = from_dt or timezone.now()
    if frequency == 'hourly':
        return base + timedelta(hours=1)
    if frequency == 'weekly':
        return base + timedelta(days=7)
    if frequency == 'custom' and custom_interval and custom_interval >= 5:
        return base + timedelta(minutes=custom_interval)
    return base + timedelta(days=1)


def run_monitoring_check(config_id: int) -> dict:
    """
    Execute a single monitoring cycle for a MonitoringConfiguration:
    capture -> compare with previous -> create ChangeLog -> optional AI report -> notify.
    """
    config = (
        MonitoringConfiguration.objects.select_related('user', 'website', 'tracked_path')
        .filter(pk=config_id)
        .first()
    )
    if not config:
        return {'status': 'not_found'}

    now = timezone.now()
    snap = capture_page_snapshot(
        website=config.website,
        tracked_path=config.tracked_path,
        user=config.user,
        snapshot_type='webtrace_capture',
    )

    config.last_checked_at = now
    config.next_check_at = compute_next_check_at(config.frequency, config.custom_interval, now)

    if snap.capture_status in ('failed', 'blocked'):
        config.last_status = snap.capture_status
        config.consecutive_failures += 1
        config.save(update_fields=['last_checked_at', 'next_check_at', 'last_status', 'consecutive_failures', 'updated_at'])

        if config.notify_on_failure:
            Notification.objects.create(
                user=config.user,
                notification_type='monitoring_failed',
                title=f'Monitoring capture failed: {config.website.normalized_domain}',
                message=snap.failure_reason or f'Capture returned status {snap.capture_status}.',
                related_website=config.website,
                related_snapshot=snap,
                link_url=f'/monitoring',
            )
        return {'status': snap.capture_status, 'snapshot_id': snap.id}

    config.last_status = 'ok'
    config.consecutive_failures = 0
    config.save(update_fields=['last_checked_at', 'next_check_at', 'last_status', 'consecutive_failures', 'updated_at'])

    prev = snap.previous_snapshot
    if not prev:
        ChangeLog.objects.create(
            website=config.website,
            tracked_path=config.tracked_path,
            previous_snapshot=None,
            current_snapshot=snap,
            change_type='initial',
            change_summary='Initial baseline snapshot captured for monitoring.',
            change_percentage=0.0,
        )
        Notification.objects.create(
            user=config.user,
            notification_type='capture_completed',
            title=f'Baseline captured for {config.website.normalized_domain}{config.tracked_path.path}',
            message='Initial monitoring snapshot saved. Future checks will detect changes against this baseline.',
            related_website=config.website,
            related_snapshot=snap,
            link_url=f'/snapshots/{snap.id}',
        )
        return {'status': 'baseline', 'snapshot_id': snap.id}

    diff_result = compute_snapshot_diff(prev, snap)
    metrics = diff_result.get('summary_metrics', {})
    text_change = metrics.get('change_percentage') or 0.0
    visual_change = metrics.get('visual_difference_percent') or 0.0
    title_changed = diff_result.get('confirmed_textual_changes', {}).get('title_changed', False)

    meaningful = text_change >= 1.5 or visual_change >= 2.0 or title_changed
    if meaningful:
        if text_change >= 35 or visual_change >= 35:
            change_type = 'major_redesign'
        elif visual_change >= 10 and text_change < 5:
            change_type = 'design'
        else:
            change_type = 'content'

        ai_report = {}
        summary_text = f'Detected {text_change:.1f}% text change and {visual_change:.1f}% visual change.'
        if config.ai_analysis_enabled:
            ai_report = generate_gemini_change_report(prev, snap, diff_result)
            if ai_report.get('executive_summary'):
                summary_text = ai_report['executive_summary'][:600]

        ChangeLog.objects.create(
            website=config.website,
            tracked_path=config.tracked_path,
            previous_snapshot=prev,
            current_snapshot=snap,
            change_type=change_type,
            change_summary=summary_text,
            change_percentage=max(text_change, visual_change),
            diff_details=diff_result,
            ai_report=ai_report,
        )

        if config.notify_on_change:
            Notification.objects.create(
                user=config.user,
                notification_type='website_changed',
                title=f'Change detected on {config.website.normalized_domain}{config.tracked_path.path}',
                message=summary_text[:300],
                related_website=config.website,
                related_snapshot=snap,
                link_url=f'/compare?a={prev.id}&b={snap.id}',
            )
        return {'status': 'changed', 'snapshot_id': snap.id, 'change_percentage': text_change}

    return {'status': 'unchanged', 'snapshot_id': snap.id}
