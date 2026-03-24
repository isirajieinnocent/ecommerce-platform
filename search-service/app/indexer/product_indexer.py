import logging
from app.elasticsearch.client import es_client, PRODUCTS_INDEX, PRODUCTS_MAPPING

logger = logging.getLogger(__name__)

class ProductIndexer:

    async def create_index(self):
        """Create the products index if it doesn't exist."""
        try:
            exists = await es_client.indices.exists(index=PRODUCTS_INDEX)
            if not exists:
                await es_client.indices.create(index=PRODUCTS_INDEX, body=PRODUCTS_MAPPING)
                logger.info(f"Created Elasticsearch index: {PRODUCTS_INDEX}")
            else:
                logger.info(f"Elasticsearch index already exists: {PRODUCTS_INDEX}")
        except Exception as e:
            logger.error(f"Failed to create Elasticsearch index: {e}")

    async def index_product(self, product: dict):
        """Index a product document."""
        try:
            await es_client.index(
                index=PRODUCTS_INDEX,
                id=product["id"],
                body=product,
            )
            logger.info(f"Indexed product: {product['id']}")
        except Exception as e:
            logger.error(f"Failed to index product {product.get('id')}: {e}")

    async def update_product(self, product_id: str, updates: dict):
        """Update a product document."""
        try:
            await es_client.update(
                index=PRODUCTS_INDEX,
                id=product_id,
                body={"doc": updates},
            )
            logger.info(f"Updated product in index: {product_id}")
        except Exception as e:
            logger.error(f"Failed to update product {product_id}: {e}")

    async def delete_product(self, product_id: str):
        """Remove a product from index."""
        try:
            await es_client.delete(index=PRODUCTS_INDEX, id=product_id)
            logger.info(f"Deleted product from index: {product_id}")
        except Exception as e:
            logger.error(f"Failed to delete product {product_id}: {e}")
