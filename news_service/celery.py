import os
from celery import Celery
from django.conf import settings

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_service.settings")

app = Celery("news_service")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# read config from Django settings with CELERY_ prefix
app.config_from_object("django.conf:settings", namespace="CELERY")

# auto discover tasks.py in installed apps
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)
