from fastapi import APIRouter, Depends, BackgroundTasks, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.orders import OrderOut, OrdersOut, OrderStatusUpdate
from app.services.orders import OrderService

router = APIRouter(tags=["Orders"], prefix="/orders")


@router.post("/from-cart/{cart_id}", status_code=status.HTTP_201_CREATED, response_model=OrderOut)
def place_order(cart_id: int, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService.place_order(current_user, cart_id, db, background_tasks)


@router.get("/mine", response_model=OrdersOut)
def my_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService.get_buyer_orders(current_user, db)


@router.get("/seller", response_model=OrdersOut)
def seller_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService.get_seller_orders(current_user, db)


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(order_id: int, update: OrderStatusUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService.update_status(current_user, order_id, update.status, db)
