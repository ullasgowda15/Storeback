import os
from celery import Celery

# Tell Celery which Django settings to use
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings.dev"
)

app = Celery("storeback")

# Read Celery config from Django settings
# All Celery settings in settings.py start with CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks.py files in all installed apps
app.autodiscover_tasks()