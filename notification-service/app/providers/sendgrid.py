import os
import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To, Email, Content

logger = logging.getLogger(__name__)

TEMPLATES = {
    "order_confirmation": """
    <h2>Order Confirmed!</h2>
    <p>Dear {customer_name},</p>
    <p>Your order #{order_number} has been confirmed. Total: ${total_amount}</p>
    """,
    "order_shipped": """
    <h2>Your Order is on the Way!</h2>
    <p>Dear {customer_name},</p>
    <p>Order #{order_number} has been shipped. Tracking: {tracking_number}</p>
    """,
    "password_reset": """
    <h2>Password Reset</h2>
    <p>Click <a href="{reset_url}">here</a> to reset your password. Expires in 1 hour.</p>
    """,
    "welcome": """
    <h2>Welcome to ECommerce!</h2>
    <p>Hi {customer_name}, your account is ready. Start shopping!</p>
    """,
    "payment_failed": """
    <h2>Payment Failed</h2>
    <p>Dear {customer_name}, your payment for order #{order_number} failed. Please update payment info.</p>
    """,
}

class SendGridProvider:
    def __init__(self):
        self.api_key = os.getenv("SENDGRID_API_KEY", "")
        self.from_email = os.getenv("FROM_EMAIL", "noreply@ecommerce.com")
        self.from_name = os.getenv("FROM_NAME", "ECommerce Platform")
        self.client = SendGridAPIClient(self.api_key)

    def send_email(self, to_email: str, to_name: str, subject: str, template: str, template_data: dict) -> dict:
        template_html = TEMPLATES.get(template, f"<p>{subject}</p>")
        if template_data:
            try:
                template_html = template_html.format(**template_data)
            except KeyError:
                pass

        message = Mail(
            from_email=Email(self.from_email, self.from_name),
            to_emails=To(to_email, to_name),
            subject=subject,
            html_content=Content("text/html", template_html),
        )

        if not self.api_key or self.api_key == "":
            logger.warning(f"SendGrid API key not set. Would have sent email to {to_email}")
            return {"status": "simulated", "to": to_email}

        response = self.client.send(message)
        return {"status": "sent", "status_code": response.status_code, "to": to_email}
