from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import List


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int | None
    seller_id: int | None
    product_title: str
    quantity: int
    price: float
    subtotal: float


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    buyer_id: int
    status: str
    total_amount: float
    created_at: datetime
    items: List[OrderItemOut]


class OrdersOut(BaseModel):
    message: str
    data: List[OrderOut]


class OrderStatusUpdate(BaseModel):
    status: str
