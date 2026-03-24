from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator

class ReviewCreate(BaseModel):
    product_id: str
    order_id: Optional[str] = None
    rating: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=3, max_length=200)
    body: str = Field(..., min_length=10)
    images: Optional[List[str]] = []

class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    title: Optional[str] = None
    body: Optional[str] = None

class ReviewResponse(BaseModel):
    id: str
    product_id: str
    user_id: str
    order_id: Optional[str]
    rating: int
    title: str
    body: str
    is_verified_purchase: bool
    is_approved: bool
    helpful_count: int
    not_helpful_count: int
    images: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ReviewSummaryResponse(BaseModel):
    product_id: str
    average_rating: float
    total_reviews: int
    rating_1: int
    rating_2: int
    rating_3: int
    rating_4: int
    rating_5: int

    class Config:
        from_attributes = True
