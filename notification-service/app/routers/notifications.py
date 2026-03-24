from typing import Optional, List
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.tasks.email_task import send_email_task
from app.tasks.sms_task import send_sms_task

router = APIRouter()

class SendEmailRequest(BaseModel):
    to_email: str
    to_name: str
    subject: str
    template: str
    template_data: dict = {}

class SendSMSRequest(BaseModel):
    to_phone: str
    message: str

class NotificationResponse(BaseModel):
    id: str
    status: str
    message: str

@router.post("/email", response_model=NotificationResponse)
async def send_email(request: SendEmailRequest):
    """Send an email notification via SendGrid."""
    task = send_email_task.delay(
        to_email=request.to_email,
        to_name=request.to_name,
        subject=request.subject,
        template=request.template,
        template_data=request.template_data,
    )
    return NotificationResponse(
        id=task.id,
        status="queued",
        message="Email notification queued for delivery"
    )

@router.post("/sms", response_model=NotificationResponse)
async def send_sms(request: SendSMSRequest):
    """Send an SMS notification via Twilio."""
    task = send_sms_task.delay(
        to_phone=request.to_phone,
        message=request.message,
    )
    return NotificationResponse(
        id=task.id,
        status="queued",
        message="SMS notification queued for delivery"
    )

@router.get("/status/{task_id}")
async def get_notification_status(task_id: str):
    """Check the status of a notification task."""
    from app.tasks.email_task import celery_app
    task = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": task.status,
        "result": task.result if task.ready() else None,
    }
