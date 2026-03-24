import asyncio
import json
import logging
import os

logger = logging.getLogger(__name__)
KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")

def start_kafka_consumer():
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
        "order-events",
        bootstrap_servers=KAFKA_SERVERS,
        group_id="recommendation-service",
        auto_offset_reset="latest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    await consumer.start()
    logger.info("Recommendation Kafka consumer started")

    try:
        async for msg in consumer:
            await handle_event(msg.value)
    finally:
        await consumer.stop()

async def handle_event(event: dict):
    from app.cache.redis_client import redis_client
    event_type = event.get("event", "")

    if event_type in ("order.confirmed", "order.delivered"):
        user_id = event.get("userId", "")
        items = event.get("items", [])
        for item in items:
            product_id = item.get("productId", "")
            if user_id and product_id:
                await redis_client.record_purchase(user_id, product_id)
                await redis_client.increment_product_popularity(product_id, 5.0)
