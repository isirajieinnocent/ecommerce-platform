import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, Float, UniqueConstraint, Index
from app.db.database import Base

class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("product_id", "user_id", name="uq_review_product_user"),
        Index("idx_reviews_product_id", "product_id"),
        Index("idx_reviews_user_id", "user_id"),
        Index("idx_reviews_rating", "rating"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    order_id = Column(String, nullable=True)  # Verified purchase
    rating = Column(Integer, nullable=False)  # 1-5
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    is_verified_purchase = Column(Boolean, default=False)
    is_approved = Column(Boolean, default=True)  # Moderation
    helpful_count = Column(Integer, default=0)
    not_helpful_count = Column(Integer, default=0)
    images = Column(Text, nullable=True)  # JSON array of image URLs
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ReviewSummary(Base):
    __tablename__ = "review_summaries"

    product_id = Column(String, primary_key=True)
    average_rating = Column(Float, default=0.0)
    total_reviews = Column(Integer, default=0)
    rating_1 = Column(Integer, default=0)
    rating_2 = Column(Integer, default=0)
    rating_3 = Column(Integer, default=0)
    rating_4 = Column(Integer, default=0)
    rating_5 = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
