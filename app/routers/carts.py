from fastapi import APIRouter, Depends, Query, status, HTTPException
from app.db.database import get_db
from app.services.carts import CartService
from sqlalchemy.orm import Session
from app.schemas.carts import CartCreate, CartUpdate, CartOut, CartOutDelete, CartsOutList
from app.core.security import get_current_user
from app.models.models import User

router = APIRouter(tags=["Carts"], prefix="/carts")


@router.get("/", status_code=status.HTTP_200_OK, response_model=CartsOutList)
def get_all_carts(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartService.get_all_carts(current_user, db, page, limit)


@router.get("/{cart_id}", status_code=status.HTTP_200_OK, response_model=CartOut)
def get_cart(cart_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartService.get_cart(current_user, db, cart_id)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=CartOut)
def create_cart(cart: CartCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartService.create_cart(current_user, db, cart)


@router.put("/{cart_id}", status_code=status.HTTP_200_OK, response_model=CartOut)
def update_cart(cart_id: int, updated_cart: CartUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartService.update_cart(current_user, db, cart_id, updated_cart)


@router.delete("/{cart_id}", status_code=status.HTTP_200_OK, response_model=CartOutDelete)
def delete_cart(cart_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartService.delete_cart(current_user, db, cart_id)
