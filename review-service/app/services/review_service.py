import json
import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update

from app.models.review import Review, ReviewSummary
from app.schemas.review import ReviewCreate, ReviewUpdate

logger = logging.getLogger(__name__)

class ReviewService:

    async def create_review(self, db: AsyncSession, user_id: str, data: ReviewCreate) -> Review:
        # Check if user already reviewed this product
        existing = await db.execute(
            select(Review).where(
                Review.product_id == data.product_id,
                Review.user_id == user_id
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("User has already reviewed this product")

        review = Review(
            product_id=data.product_id,
            user_id=user_id,
            order_id=data.order_id,
            rating=data.rating,
            title=data.title,
            body=data.body,
            is_verified_purchase=data.order_id is not None,
            images=json.dumps(data.images) if data.images else None,
        )
        db.add(review)
        await db.flush()
        await db.refresh(review)

        # Update summary
        await self._update_summary(db, data.product_id)
        return review

    async def get_reviews(
        self, db: AsyncSession, product_id: str,
        page: int = 1, limit: int = 20,
        sort: str = "newest"
    ):
        query = select(Review).where(
            Review.product_id == product_id,
            Review.is_approved == True
        )

        if sort == "newest":
            query = query.order_by(Review.created_at.desc())
        elif sort == "highest":
            query = query.order_by(Review.rating.desc())
        elif sort == "lowest":
            query = query.order_by(Review.rating.asc())
        elif sort == "helpful":
            query = query.order_by(Review.helpful_count.desc())

        count_q = select(func.count()).select_from(query.subquery())
        total = (await db.execute(count_q)).scalar_one()

        query = query.offset((page - 1) * limit).limit(limit)
        result = await db.execute(query)
        reviews = result.scalars().all()

        return reviews, total

    async def get_summary(self, db: AsyncSession, product_id: str) -> Optional[ReviewSummary]:
        result = await db.execute(
            select(ReviewSummary).where(ReviewSummary.product_id == product_id)
        )
        return result.scalar_one_or_none()

    async def update_review(self, db: AsyncSession, review_id: str, user_id: str, data: ReviewUpdate) -> Review:
        result = await db.execute(
            select(Review).where(Review.id == review_id, Review.user_id == user_id)
        )
        review = result.scalar_one_or_none()
        if not review:
            raise ValueError("Review not found or not authorized")

        if data.rating is not None:
            review.rating = data.rating
        if data.title is not None:
            review.title = data.title
        if data.body is not None:
            review.body = data.body

        await db.flush()
        await self._update_summary(db, review.product_id)
        return review

    async def delete_review(self, db: AsyncSession, review_id: str, user_id: str) -> bool:
        result = await db.execute(
            select(Review).where(Review.id == review_id, Review.user_id == user_id)
        )
        review = result.scalar_one_or_none()
        if not review:
            return False

        product_id = review.product_id
        await db.delete(review)
        await db.flush()
        await self._update_summary(db, product_id)
        return True

    async def vote_helpful(self, db: AsyncSession, review_id: str, helpful: bool):
        col = Review.helpful_count if helpful else Review.not_helpful_count
        await db.execute(
            update(Review).where(Review.id == review_id).values({col: col + 1})
        )

    async def _update_summary(self, db: AsyncSession, product_id: str):
        """Recompute and upsert review summary for a product."""
        result = await db.execute(
            select(
                func.count(Review.id).label("total"),
                func.avg(Review.rating).label("avg_rating"),
                func.sum((Review.rating == 1).cast(func.Integer)).label("r1"),
                func.sum((Review.rating == 2).cast(func.Integer)).label("r2"),
                func.sum((Review.rating == 3).cast(func.Integer)).label("r3"),
                func.sum((Review.rating == 4).cast(func.Integer)).label("r4"),
                func.sum((Review.rating == 5).cast(func.Integer)).label("r5"),
            ).where(Review.product_id == product_id, Review.is_approved == True)
        )
        row = result.one()

        summary_result = await db.execute(
            select(ReviewSummary).where(ReviewSummary.product_id == product_id)
        )
        summary = summary_result.scalar_one_or_none()

        if summary is None:
            summary = ReviewSummary(product_id=product_id)
            db.add(summary)

        summary.total_reviews = row.total or 0
        summary.average_rating = round(float(row.avg_rating or 0), 2)
        summary.rating_1 = row.r1 or 0
        summary.rating_2 = row.r2 or 0
        summary.rating_3 = row.r3 or 0
        summary.rating_4 = row.r4 or 0
        summary.rating_5 = row.r5 or 0
