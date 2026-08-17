from pydantic import BaseModel


class SellerStats(BaseModel):
    products: int
    active_products: int
    orders: int
    pending_orders: int
    revenue: float
    average_rating: float
