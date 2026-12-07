import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('webtrace')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'dispatch-due-monitors-every-minute': {
        'task': 'monitoring.tasks.dispatch_due_monitors',
        'schedule': crontab(minute='*'),
    },
}
