import asyncio
import json
import logging
import os

logger = logging.getLogger(__name__)

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPICS = ["order-events", "payment-events", "user-events"]

def start_kafka_consumer():
    """Start Kafka consumer in a new event loop (for thread)."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(consume())
    except Exception as e:
        logger.error(f"Kafka consumer error: {e}")
    finally:
        loop.close()

async def consume():
    from aiokafka import AIOKafkaConsumer
    consumer = AIOKafkaConsumer(
        *TOPICS,
        bootstrap_servers=KAFKA_SERVERS,
        group_id="notification-service",
        auto_offset_reset="latest",
        enable_auto_commit=True,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    await consumer.start()
    logger.info(f"Notification Kafka consumer started. Subscribed to: {TOPICS}")

    try:
        async for msg in consumer:
            await handle_event(msg.value)
    finally:
        await consumer.stop()

async def handle_event(event: dict):
    event_type = event.get("event", "")
    logger.info(f"Processing event: {event_type}")

    if event_type == "order.created":
        from app.tasks.email_task import send_email_task
        send_email_task.delay(
            to_email=event.get("user_email", ""),
            to_name=event.get("user_name", "Customer"),
            subject=f"Order #{event.get('orderNumber', '')} Confirmed",
            template="order_confirmation",
            template_data={
                "customer_name": event.get("user_name", "Customer"),
                "order_number": event.get("orderNumber", ""),
                "total_amount": event.get("totalAmount", "0.00"),
            },
        )

    elif event_type == "order.shipped":
        from app.tasks.email_task import send_email_task
        from app.tasks.sms_task import send_sms_task
        send_email_task.delay(
            to_email=event.get("user_email", ""),
            to_name=event.get("user_name", "Customer"),
            subject=f"Order #{event.get('orderNumber', '')} Shipped!",
            template="order_shipped",
            template_data={
                "customer_name": event.get("user_name", "Customer"),
                "order_number": event.get("orderNumber", ""),
                "tracking_number": event.get("trackingNumber", ""),
            },
        )
        if event.get("user_phone"):
            send_sms_task.delay(
                to_phone=event.get("user_phone"),
                message=f"Your order #{event.get('orderNumber', '')} is shipped! Track: {event.get('trackingNumber', '')}",
            )

    elif event_type == "payment.failed":
        from app.tasks.email_task import send_email_task
        send_email_task.delay(
            to_email=event.get("user_email", ""),
            to_name=event.get("user_name", "Customer"),
            subject="Payment Failed - Action Required",
            template="payment_failed",
            template_data={
                "customer_name": event.get("user_name", "Customer"),
                "order_number": event.get("orderId", ""),
            },
        )
