from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse, ReviewSummaryResponse
from app.services.review_service import ReviewService

router = APIRouter()
service = ReviewService()

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    data: ReviewCreate,
    x_user_id: str = Header(...),
    db: AsyncSession = Depends(get_db),
):
    try:
        review = await service.create_review(db, x_user_id, data)
        return review
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

@router.get("/product/{product_id}", response_model=dict)
async def get_product_reviews(
    product_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("newest", enum=["newest", "highest", "lowest", "helpful"]),
    db: AsyncSession = Depends(get_db),
):
    reviews, total = await service.get_reviews(db, product_id, page, limit, sort)
    return {
        "reviews": [ReviewResponse.model_validate(r) for r in reviews],
        "total": total,
        "page": page,
        "limit": limit,
    }

@router.get("/product/{product_id}/summary", response_model=ReviewSummaryResponse)
async def get_review_summary(product_id: str, db: AsyncSession = Depends(get_db)):
    summary = await service.get_summary(db, product_id)
    if not summary:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No reviews for this product")
    return summary

@router.put("/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: str,
    data: ReviewUpdate,
    x_user_id: str = Header(...),
    db: AsyncSession = Depends(get_db),
):
    try:
        review = await service.update_review(db, review_id, x_user_id, data)
        return review
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: str,
    x_user_id: str = Header(...),
    db: AsyncSession = Depends(get_db),
):
    deleted = await service.delete_review(db, review_id, x_user_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

@router.post("/{review_id}/helpful")
async def vote_helpful(
    review_id: str,
    helpful: bool = Query(...),
    db: AsyncSession = Depends(get_db),
):
    await service.vote_helpful(db, review_id, helpful)
    return {"message": "Vote recorded"}
