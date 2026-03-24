import os
from elasticsearch import AsyncElasticsearch

ES_HOST = os.getenv("ELASTICSEARCH_URL", "http://elasticsearch:9200")

es_client = AsyncElasticsearch(
    hosts=[ES_HOST],
    retry_on_timeout=True,
    max_retries=3,
)

PRODUCTS_INDEX = "products"

PRODUCTS_MAPPING = {
    "mappings": {
        "properties": {
            "id": {"type": "keyword"},
            "sku": {"type": "keyword"},
            "name": {
                "type": "text",
                "analyzer": "standard",
                "fields": {
                    "keyword": {"type": "keyword"},
                    "suggest": {"type": "completion"}
                }
            },
            "description": {"type": "text", "analyzer": "standard"},
            "short_description": {"type": "text"},
            "brand": {"type": "keyword"},
            "category_id": {"type": "keyword"},
            "category_name": {"type": "keyword"},
            "price": {"type": "float"},
            "compare_at_price": {"type": "float"},
            "tags": {"type": "keyword"},
            "images": {"type": "keyword"},
            "attributes": {"type": "object"},
            "is_active": {"type": "boolean"},
            "created_at": {"type": "date"},
            "updated_at": {"type": "date"},
        }
    },
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 1,
        "analysis": {
            "analyzer": {
                "product_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase", "stop", "porter_stem"]
                }
            }
        }
    }
}
