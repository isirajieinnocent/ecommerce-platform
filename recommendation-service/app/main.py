import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.cache.redis_client import redis_client
from app.routers import recommendations
from app.consumers.kafka_consumer import start_kafka_consumer

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_client.initialize()
    consumer_thread = threading.Thread(target=start_kafka_consumer, daemon=True)
    consumer_thread.start()
    logger.info("Recommendation service started")
    yield
    await redis_client.close()
    logger.info("Recommendation service shutting down")

app = FastAPI(
    title="Recommendation Service",
    description="Product recommendations using collaborative filtering",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "recommendation-service"}

app.include_router(recommendations.router, prefix="/v1/recommendations", tags=["recommendations"])
