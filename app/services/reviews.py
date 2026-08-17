from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from fastapi import HTTPException
from app.models.models import Review, Product, User, Order, OrderItem
from app.schemas.reviews import ReviewCreate


class ReviewService:
    @staticmethod
    def list_reviews(db: Session, product_id: int):
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        reviews = db.query(Review).options(joinedload(Review.buyer)).filter(Review.product_id == product_id).order_by(Review.created_at.desc()).all()
        data = []
        for r in reviews:
            item = {"id": r.id, "product_id": r.product_id, "buyer_id": r.buyer_id, "rating": r.rating, "comment": r.comment, "created_at": r.created_at, "buyer_name": r.buyer.full_name if r.buyer else "Buyer"}
            data.append(item)
        avg = round(sum(r.rating for r in reviews) / len(reviews), 1) if reviews else 0.0
        return {"message": "Product reviews", "average_rating": avg, "total_reviews": len(reviews), "data": data}

    @staticmethod
    def create_review(db: Session, product_id: int, buyer: User, payload: ReviewCreate):
        if buyer.role != "buyer":
            raise HTTPException(status_code=403, detail="Only buyers can review products")
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        existing = db.query(Review).filter(Review.product_id == product_id, Review.buyer_id == buyer.id).first()
        if existing:
            raise HTTPException(status_code=409, detail="You have already reviewed this product")
        purchased = (
            db.query(OrderItem.id)
            .join(Order, Order.id == OrderItem.order_id)
            .filter(Order.buyer_id == buyer.id, OrderItem.product_id == product_id)
            .first()
        )
        if not purchased:
            raise HTTPException(status_code=403, detail="You can review a product only after ordering it")
        review = Review(product_id=product_id, buyer_id=buyer.id, rating=payload.rating, comment=payload.comment.strip())
        db.add(review)
        db.flush()
        avg = db.query(func.avg(Review.rating)).filter(Review.product_id == product_id).scalar() or 0
        product.rating = round(float(avg), 1)
        db.commit()
        db.refresh(review)
        return {"message": "Review submitted", "data": review}
