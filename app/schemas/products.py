from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import List, Optional
from app.schemas.categories import CategoryBase


class ProductCreate(BaseModel):
    title: str
    description: str
    price: int = Field(ge=0)
    discount_percentage: float = Field(default=0, ge=0, le=100)
    rating: float = Field(default=0, ge=0, le=5)
    stock: int = Field(default=0, ge=0)
    brand: str
    thumbnail: str
    images: List[str]
    is_published: bool = True
    category_id: int


class ProductUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[int] = Field(default=None, ge=0)
    discount_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    rating: Optional[float] = Field(default=None, ge=0, le=5)
    stock: Optional[int] = Field(default=None, ge=0)
    brand: Optional[str] = None
    thumbnail: Optional[str] = None
    images: Optional[List[str]] = None
    is_published: Optional[bool] = None
    category_id: Optional[int] = None


class ProductBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str]
    price: int
    discount_percentage: float
    rating: float
    stock: int
    brand: str
    thumbnail: str
    images: List[str]
    is_published: bool
    created_at: datetime
    category_id: int
    category: CategoryBase
    seller_id: Optional[int] = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    message: str
    data: ProductBase


class ProductsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    message: str
    data: List[ProductBase]


class ProductOutDelete(ProductOut):
    pass
