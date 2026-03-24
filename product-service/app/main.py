import asyncio
import logging
import os
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db.database import engine, Base
from app.routers import products, categories

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")
    yield
    # Cleanup on shutdown
    await engine.dispose()
    logger.info("Product service shutting down")

app = FastAPI(
    title="Product Service",
    description="Manages products and categories for the ecommerce platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "unknown")
    logger.info("request_started", method=request.method, path=request.url.path, request_id=request_id)
    response = await call_next(request)
    logger.info("request_completed", status_code=response.status_code, request_id=request_id)
    return response

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "product-service"}

@app.get("/ready")
async def ready():
    return {"status": "ready", "service": "product-service"}

app.include_router(products.router, prefix="/v1/products", tags=["products"])
app.include_router(categories.router, prefix="/v1/categories", tags=["categories"])
