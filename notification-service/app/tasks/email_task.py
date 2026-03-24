import os
import logging
from celery import Celery

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/3")

celery_app = Celery(
    "notification-service",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_email_task(self, to_email: str, to_name: str, subject: str, template: str, template_data: dict):
    """Send an email using SendGrid."""
    try:
        from app.providers.sendgrid import SendGridProvider
        provider = SendGridProvider()
        result = provider.send_email(
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            template=template,
            template_data=template_data,
        )
        logger.info(f"Email sent to {to_email}: {result}")
        return {"status": "sent", "to": to_email}
    except Exception as exc:
        logger.error(f"Failed to send email to {to_email}: {exc}")
        raise self.retry(exc=exc)
