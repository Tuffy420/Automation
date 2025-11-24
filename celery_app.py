import os
from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "seo_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["tasks"]
)

celery_app.conf.timezone = "Asia/Kolkata"

# Use a single queue
QUEUE_NAME = "seo_reports"

celery_app.conf.beat_schedule = {
    "test_seo_report": {
        "task": "tasks.fetch_and_email_report",
        "schedule": crontab(minute="*/2"),  # every 2 mins
        "options": {"queue": QUEUE_NAME},
    },
}

celery_app.conf.task_routes = {
    "tasks.fetch_and_email_report": {"queue": QUEUE_NAME},
}
