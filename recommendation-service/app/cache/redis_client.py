import json
import os
import logging
from typing import Optional, List
import redis.asyncio as redis

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self.RECO_TTL = 3600  # 1 hour cache

    async def initialize(self):
        host = os.getenv("REDIS_HOST", "localhost")
        port = int(os.getenv("REDIS_PORT", "6379"))
        password = os.getenv("REDIS_PASSWORD", "")
        db = int(os.getenv("REDIS_DB", "4"))

        self.client = redis.Redis(
            host=host,
            port=port,
            password=password or None,
            db=db,
            decode_responses=True,
        )
        await self.client.ping()
        logger.info("Connected to Redis")

    async def close(self):
        if self.client:
            await self.client.close()

    async def get_recommendations(self, key: str) -> Optional[List[str]]:
        val = await self.client.get(key)
        if val:
            return json.loads(val)
        return None

    async def set_recommendations(self, key: str, product_ids: List[str]):
        await self.client.setex(key, self.RECO_TTL, json.dumps(product_ids))

    async def record_view(self, user_id: str, product_id: str):
        """Track product views for collaborative filtering."""
        key = f"user_views:{user_id}"
        await self.client.zadd(key, {product_id: 1.0}, incr=True)
        await self.client.expire(key, 30 * 24 * 3600)  # 30 days

    async def record_purchase(self, user_id: str, product_id: str):
        """Track purchases with higher weight."""
        key = f"user_purchases:{user_id}"
        await self.client.zadd(key, {product_id: 3.0}, incr=True)
        await self.client.expire(key, 90 * 24 * 3600)  # 90 days

    async def get_user_interactions(self, user_id: str) -> dict:
        """Get all user interaction data."""
        view_key = f"user_views:{user_id}"
        purchase_key = f"user_purchases:{user_id}"

        views = await self.client.zrange(view_key, 0, -1, withscores=True)
        purchases = await self.client.zrange(purchase_key, 0, -1, withscores=True)

        interactions = {}
        for product_id, score in views:
            interactions[product_id] = score
        for product_id, score in purchases:
            interactions[product_id] = interactions.get(product_id, 0) + score * 3

        return interactions

    async def get_similar_users(self, user_id: str, limit: int = 10) -> List[str]:
        """Get users with similar viewing patterns."""
        key = f"similar_users:{user_id}"
        result = await self.client.lrange(key, 0, limit - 1)
        return result

    async def set_similar_users(self, user_id: str, similar_users: List[str]):
        key = f"similar_users:{user_id}"
        if similar_users:
            await self.client.delete(key)
            await self.client.rpush(key, *similar_users)
            await self.client.expire(key, 24 * 3600)

    async def get_popular_products(self, limit: int = 20) -> List[str]:
        """Get globally popular products."""
        result = await self.client.zrevrange("popular_products", 0, limit - 1)
        return list(result)

    async def increment_product_popularity(self, product_id: str, score: float = 1.0):
        await self.client.zadd("popular_products", {product_id: score}, incr=True)


redis_client = RedisClient()
