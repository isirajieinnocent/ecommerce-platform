import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import notifications
from app.consumers.kafka_consumer import start_kafka_consumer

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start Kafka consumer in background thread
    consumer_thread = threading.Thread(target=start_kafka_consumer, daemon=True)
    consumer_thread.start()
    logger.info("Kafka consumer started")
    yield
    logger.info("Notification service shutting down")

app = FastAPI(
    title="Notification Service",
    description="Handles email and SMS notifications",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "notification-service"}

@app.get("/ready")
async def ready():
    return {"status": "ready", "service": "notification-service"}

app.include_router(notifications.router, prefix="/v1/notifications", tags=["notifications"])
