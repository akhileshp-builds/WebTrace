from celery import shared_task
from django.utils import timezone

from .models import MonitoringConfiguration
from .services import run_monitoring_check


@shared_task(name='monitoring.tasks.execute_monitor_task')
def execute_monitor_task(config_id: int):
    return run_monitoring_check(config_id)


@shared_task(name='monitoring.tasks.dispatch_due_monitors')
def dispatch_due_monitors():
    now = timezone.now()
    due_ids = list(
        MonitoringConfiguration.objects.filter(
            is_active=True,
            next_check_at__lte=now,
        ).values_list('id', flat=True)
    )
    for cfg_id in due_ids:
        execute_monitor_task.delay(cfg_id)
    return {'dispatched': len(due_ids)}
