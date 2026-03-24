from typing import List, Optional
from fastapi import APIRouter, Header, Query
from pydantic import BaseModel

from app.cache.redis_client import redis_client
from app.models.collaborative_filter import get_model

router = APIRouter()

class RecommendationResponse(BaseModel):
    user_id: Optional[str]
    product_ids: List[str]
    source: str

@router.get("/user", response_model=RecommendationResponse)
async def get_user_recommendations(
    x_user_id: str = Header(...),
    limit: int = Query(10, ge=1, le=50),
):
    """Get personalized recommendations for the authenticated user."""
    cache_key = f"reco:user:{x_user_id}:{limit}"
    cached = await redis_client.get_recommendations(cache_key)
    if cached:
        return RecommendationResponse(user_id=x_user_id, product_ids=cached, source="cache")

    # Try collaborative filtering model
    model = get_model()
    recs = model.recommend_for_user(x_user_id, n_recommendations=limit)

    if recs:
        product_ids = [pid for pid, score in recs]
        await redis_client.set_recommendations(cache_key, product_ids)
        return RecommendationResponse(user_id=x_user_id, product_ids=product_ids, source="collaborative_filtering")

    # Fallback to popular products
    popular = await redis_client.get_popular_products(limit=limit)
    return RecommendationResponse(user_id=x_user_id, product_ids=popular, source="popular")

@router.get("/product/{product_id}/similar", response_model=RecommendationResponse)
async def get_similar_products(
    product_id: str,
    limit: int = Query(10, ge=1, le=50),
):
    """Get products similar to the given product."""
    cache_key = f"reco:similar:{product_id}:{limit}"
    cached = await redis_client.get_recommendations(cache_key)
    if cached:
        return RecommendationResponse(user_id=None, product_ids=cached, source="cache")

    model = get_model()
    similar = model.similar_items(product_id, n=limit)

    if similar:
        product_ids = [pid for pid, score in similar]
        await redis_client.set_recommendations(cache_key, product_ids)
        return RecommendationResponse(user_id=None, product_ids=product_ids, source="item_based_cf")

    return RecommendationResponse(user_id=None, product_ids=[], source="no_data")

@router.post("/track/view")
async def track_product_view(
    product_id: str,
    x_user_id: str = Header(...),
):
    """Record that a user viewed a product (for model training)."""
    await redis_client.record_view(x_user_id, product_id)
    await redis_client.increment_product_popularity(product_id, 1.0)
    return {"recorded": True}

@router.post("/track/purchase")
async def track_purchase(
    product_id: str,
    x_user_id: str = Header(...),
):
    """Record that a user purchased a product (for model training)."""
    await redis_client.record_purchase(x_user_id, product_id)
    await redis_client.increment_product_popularity(product_id, 5.0)
    return {"recorded": True}

@router.get("/popular", response_model=RecommendationResponse)
async def get_popular_products(limit: int = Query(20, ge=1, le=100)):
    """Get globally popular products."""
    popular = await redis_client.get_popular_products(limit=limit)
    return RecommendationResponse(user_id=None, product_ids=popular, source="popular")
