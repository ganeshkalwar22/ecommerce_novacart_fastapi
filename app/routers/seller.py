from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import require_role
from app.models.models import User, Product, OrderItem, Order, Review
from app.schemas.seller import SellerStats

router = APIRouter(prefix="/seller", tags=["Seller Dashboard"])


@router.get("/stats", response_model=SellerStats)
def seller_stats(current_user: User = Depends(require_role("seller")), db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.seller_id == current_user.id).count()
    active_products = db.query(Product).filter(Product.seller_id == current_user.id, Product.is_published.is_(True)).count()
    order_ids = db.query(OrderItem.order_id).filter(OrderItem.seller_id == current_user.id).distinct().subquery()
    orders = db.query(Order).filter(Order.id.in_(order_ids)).count()
    pending = db.query(Order).join(OrderItem, OrderItem.order_id == Order.id).filter(OrderItem.seller_id == current_user.id, Order.status == "pending").distinct().count()
    revenue = db.query(func.coalesce(func.sum(OrderItem.subtotal), 0)).filter(OrderItem.seller_id == current_user.id).scalar() or 0
    avg = db.query(func.avg(Review.rating)).join(Product, Product.id == Review.product_id).filter(Product.seller_id == current_user.id).scalar()
    return SellerStats(products=products, active_products=active_products, orders=orders, pending_orders=pending, revenue=float(revenue), average_rating=round(float(avg), 1) if avg is not None else 0.0)
