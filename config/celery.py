import os

from celery import Celery


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")

# Подхватываем CELERY_* из settings.py
app.config_from_object("django.conf:settings", namespace="CELERY")

# Авто-обнаружение задач из tasks.py
app.autodiscover_tasks()
