from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=2, max_length=1000)


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    buyer_id: int
    rating: int
    comment: str
    created_at: datetime
    buyer_name: str | None = None


class ReviewsOut(BaseModel):
    message: str
    average_rating: float
    total_reviews: int
    data: list[ReviewOut]
