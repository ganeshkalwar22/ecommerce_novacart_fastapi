from pydantic import BaseModel, ConfigDict
from typing import List
from datetime import datetime
from app.schemas.products import ProductBase


class ProductBaseCart(ProductBase):
    model_config = ConfigDict(from_attributes=True)


class CartItemBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    quantity: int
    subtotal: float
    product: ProductBaseCart


class CartBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    total_amount: float
    cart_items: List[CartItemBase]


class CartOutBase(CartBase):
    pass


class CartOut(BaseModel):
    message: str
    data: CartBase


class CartsOutList(BaseModel):
    message: str
    data: List[CartBase]


class CartOutDelete(BaseModel):
    message: str
    data: CartOutBase


class CartItemCreate(BaseModel):
    product_id: int
    quantity: int


class CartCreate(BaseModel):
    cart_items: List[CartItemCreate]


class CartUpdate(CartCreate):
    pass
