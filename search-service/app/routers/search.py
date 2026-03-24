from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

from app.elasticsearch.client import es_client, PRODUCTS_INDEX

router = APIRouter()

class SearchResult(BaseModel):
    hits: List[Dict[str, Any]]
    total: int
    page: int
    limit: int
    pages: int
    took_ms: int

class SuggestResult(BaseModel):
    suggestions: List[str]

@router.get("", response_model=SearchResult)
async def search_products(
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category_id: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort: str = Query("_score", enum=["_score", "price_asc", "price_desc", "newest"]),
):
    """Full-text search for products."""
    must_clauses = [
        {
            "multi_match": {
                "query": q,
                "fields": ["name^3", "description", "brand^2", "tags", "sku"],
                "type": "best_fields",
                "fuzziness": "AUTO",
            }
        },
        {"term": {"is_active": True}}
    ]

    filter_clauses = []
    if category_id:
        filter_clauses.append({"term": {"category_id": category_id}})
    if brand:
        filter_clauses.append({"term": {"brand": brand}})
    if min_price is not None or max_price is not None:
        price_range = {}
        if min_price is not None:
            price_range["gte"] = min_price
        if max_price is not None:
            price_range["lte"] = max_price
        filter_clauses.append({"range": {"price": price_range}})

    query = {
        "bool": {
            "must": must_clauses,
            "filter": filter_clauses,
        }
    }

    sort_options = {
        "_score": [{"_score": "desc"}],
        "price_asc": [{"price": "asc"}],
        "price_desc": [{"price": "desc"}],
        "newest": [{"created_at": "desc"}],
    }

    body = {
        "query": query,
        "sort": sort_options.get(sort, [{"_score": "desc"}]),
        "from": (page - 1) * limit,
        "size": limit,
        "highlight": {
            "fields": {
                "name": {},
                "description": {"number_of_fragments": 2}
            }
        },
        "aggs": {
            "brands": {"terms": {"field": "brand", "size": 20}},
            "price_stats": {"stats": {"field": "price"}},
        }
    }

    response = await es_client.search(index=PRODUCTS_INDEX, body=body)
    total = response["hits"]["total"]["value"]
    hits = [
        {**hit["_source"], "score": hit["_score"], "highlights": hit.get("highlight", {})}
        for hit in response["hits"]["hits"]
    ]

    return SearchResult(
        hits=hits,
        total=total,
        page=page,
        limit=limit,
        pages=(total + limit - 1) // limit,
        took_ms=response["took"],
    )

@router.get("/suggest", response_model=SuggestResult)
async def suggest(q: str = Query(..., min_length=1)):
    """Get search suggestions/autocomplete."""
    body = {
        "suggest": {
            "product-suggest": {
                "prefix": q,
                "completion": {
                    "field": "name.suggest",
                    "size": 10,
                    "fuzzy": {"fuzziness": 1}
                }
            }
        }
    }
    response = await es_client.search(index=PRODUCTS_INDEX, body=body)
    suggestions = [
        option["text"]
        for option in response["suggest"]["product-suggest"][0]["options"]
    ]
    return SuggestResult(suggestions=suggestions)

@router.get("/facets")
async def get_facets(category_id: Optional[str] = None):
    """Get aggregated facets for filtering."""
    filter_clauses = [{"term": {"is_active": True}}]
    if category_id:
        filter_clauses.append({"term": {"category_id": category_id}})

    body = {
        "query": {"bool": {"filter": filter_clauses}},
        "size": 0,
        "aggs": {
            "brands": {"terms": {"field": "brand", "size": 50}},
            "price_ranges": {
                "range": {
                    "field": "price",
                    "ranges": [
                        {"to": 25},
                        {"from": 25, "to": 50},
                        {"from": 50, "to": 100},
                        {"from": 100, "to": 500},
                        {"from": 500}
                    ]
                }
            },
            "categories": {"terms": {"field": "category_id", "size": 20}},
        }
    }

    response = await es_client.search(index=PRODUCTS_INDEX, body=body)
    return {"facets": response["aggregations"]}
