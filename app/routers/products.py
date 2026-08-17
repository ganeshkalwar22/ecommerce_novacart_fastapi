from fastapi import APIRouter, Depends, Query, status, HTTPException
from app.db.database import get_db
from app.services.products import ProductService
from sqlalchemy.orm import Session
from app.schemas.products import ProductCreate, ProductOut, ProductsOut, ProductOutDelete, ProductUpdate
from app.core.security import get_current_user
from app.models.models import User

router = APIRouter(tags=["Products"], prefix="/products")


@router.get("/", status_code=status.HTTP_200_OK, response_model=ProductsOut)
def get_all_products(db: Session = Depends(get_db), page: int = Query(1, ge=1), limit: int = Query(12, ge=1, le=100), search: str | None = Query("")):
    return ProductService.get_all_products(db, page, limit, search or "")


@router.get("/mine", status_code=status.HTTP_200_OK, response_model=ProductsOut)
def get_my_products(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role not in ("seller", "admin"):
        raise HTTPException(status_code=403, detail="Seller role required")
    return ProductService.get_seller_products(db, current_user)


@router.get("/{product_id}", status_code=status.HTTP_200_OK, response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return ProductService.get_product(db, product_id)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=ProductOut)
def create_product(product: ProductCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role not in ("seller", "admin"):
        raise HTTPException(status_code=403, detail="Only sellers can add products")
    return ProductService.create_product(db, product, current_user)


@router.put("/{product_id}", status_code=status.HTTP_200_OK, response_model=ProductOut)
def update_product(product_id: int, updated_product: ProductUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return ProductService.update_product(db, product_id, updated_product, current_user)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.delete("/{product_id}", status_code=status.HTTP_200_OK, response_model=ProductOutDelete)
def delete_product(product_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return ProductService.delete_product(db, product_id, current_user)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
