import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.elasticsearch.client import es_client
from app.indexer.product_indexer import ProductIndexer
from app.routers import search
from app.consumers.kafka_consumer import start_kafka_consumer

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Elasticsearch index
    indexer = ProductIndexer()
    await indexer.create_index()
    logger.info("Elasticsearch index initialized")

    # Start Kafka consumer in background
    consumer_thread = threading.Thread(target=start_kafka_consumer, daemon=True)
    consumer_thread.start()
    logger.info("Kafka consumer started")

    yield

    await es_client.close()
    logger.info("Search service shutting down")

app = FastAPI(
    title="Search Service",
    description="Full-text search powered by Elasticsearch",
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
    return {"status": "healthy", "service": "search-service"}

@app.get("/ready")
async def ready():
    try:
        info = await es_client.info()
        return {"status": "ready", "elasticsearch": "connected"}
    except Exception:
        return {"status": "not_ready", "elasticsearch": "disconnected"}

app.include_router(search.router, prefix="/v1/search", tags=["search"])
