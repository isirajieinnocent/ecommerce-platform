import logging
from app.tasks.email_task import celery_app

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_sms_task(self, to_phone: str, message: str):
    """Send an SMS using Twilio."""
    try:
        from app.providers.twilio import TwilioProvider
        provider = TwilioProvider()
        result = provider.send_sms(to_phone=to_phone, message=message)
        logger.info(f"SMS sent to {to_phone}: {result}")
        return {"status": "sent", "to": to_phone}
    except Exception as exc:
        logger.error(f"Failed to send SMS to {to_phone}: {exc}")
        raise self.retry(exc=exc)
