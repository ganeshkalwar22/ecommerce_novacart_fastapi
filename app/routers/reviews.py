from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.reviews import ReviewCreate, ReviewOut, ReviewsOut
from app.services.reviews import ReviewService

router = APIRouter(prefix="/products", tags=["Reviews"])


@router.get("/{product_id}/reviews", response_model=ReviewsOut)
def get_reviews(product_id: int, db: Session = Depends(get_db)):
    return ReviewService.list_reviews(db, product_id)


@router.post("/{product_id}/reviews", status_code=status.HTTP_201_CREATED)
def create_review(product_id: int, payload: ReviewCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ReviewService.create_review(db, product_id, current_user, payload)
