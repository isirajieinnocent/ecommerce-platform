"""
Background job to retrain the collaborative filtering model.
Run periodically (e.g., via Kubernetes CronJob or cron).
"""
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def retrain():
    """Fetch interactions from Redis and retrain the CF model."""
    import redis.asyncio as aioredis
    from app.models.collaborative_filter import CollaborativeFilter, set_model

    host = os.getenv("REDIS_HOST", "localhost")
    port = int(os.getenv("REDIS_PORT", "6379"))
    db = int(os.getenv("REDIS_DB", "4"))

    client = aioredis.Redis(host=host, port=port, db=db, decode_responses=True)

    logger.info("Fetching user interaction data from Redis...")

    # Collect all users with view data
    view_keys = await client.keys("user_views:*")
    purchase_keys = await client.keys("user_purchases:*")

    all_user_ids = set()
    for key in view_keys:
        user_id = key.replace("user_views:", "")
        all_user_ids.add(user_id)
    for key in purchase_keys:
        user_id = key.replace("user_purchases:", "")
        all_user_ids.add(user_id)

    if not all_user_ids:
        logger.warning("No user interaction data found. Skipping retraining.")
        await client.close()
        return

    interactions = {}
    for user_id in all_user_ids:
        user_interactions = {}

        views = await client.zrange(f"user_views:{user_id}", 0, -1, withscores=True)
        for product_id, score in views:
            user_interactions[product_id] = score

        purchases = await client.zrange(f"user_purchases:{user_id}", 0, -1, withscores=True)
        for product_id, score in purchases:
            user_interactions[product_id] = user_interactions.get(product_id, 0) + score * 3

        if user_interactions:
            interactions[user_id] = user_interactions

    logger.info(f"Training model with {len(interactions)} users")

    model = CollaborativeFilter()
    model.fit(interactions)
    set_model(model)

    # Clear recommendation caches
    reco_keys = await client.keys("reco:*")
    if reco_keys:
        await client.delete(*reco_keys)
        logger.info(f"Cleared {len(reco_keys)} cached recommendations")

    logger.info("Model retrained successfully")
    await client.close()

if __name__ == "__main__":
    asyncio.run(retrain())
