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
    from app.indexer.product_indexer import ProductIndexer

    consumer = AIOKafkaConsumer(
        "product-events",
        bootstrap_servers=KAFKA_SERVERS,
        group_id="search-service",
        auto_offset_reset="latest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    await consumer.start()
    indexer = ProductIndexer()
    logger.info("Search Kafka consumer started")

    try:
        async for msg in consumer:
            event = msg.value
            event_type = event.get("event", "")
            data = event.get("data", {})

            if event_type == "product.created":
                await indexer.index_product(data)
            elif event_type == "product.updated":
                product_id = data.get("id")
                if product_id:
                    await indexer.update_product(product_id, data)
            elif event_type == "product.deleted":
                product_id = data.get("id")
                if product_id:
                    await indexer.delete_product(product_id)
    finally:
        await consumer.stop()
