import os
import logging
from twilio.rest import Client as TwilioClient

logger = logging.getLogger(__name__)

class TwilioProvider:
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
        self.from_phone = os.getenv("TWILIO_PHONE_NUMBER", "+1234567890")

    def send_sms(self, to_phone: str, message: str) -> dict:
        if not self.account_sid or not self.auth_token:
            logger.warning(f"Twilio credentials not set. Would have sent SMS to {to_phone}: {message}")
            return {"status": "simulated", "to": to_phone}

        client = TwilioClient(self.account_sid, self.auth_token)
        msg = client.messages.create(
            body=message,
            from_=self.from_phone,
            to=to_phone,
        )
        return {"status": "sent", "sid": msg.sid, "to": to_phone}
