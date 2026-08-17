from fastapi import APIRouter, Depends, Query, status, HTTPException
from app.db.database import get_db
from app.services.categories import CategoryService
from sqlalchemy.orm import Session
from app.schemas.categories import CategoryCreate, CategoryOut, CategoriesOut, CategoryOutDelete, CategoryUpdate
from app.core.security import get_current_user, check_admin_role
from app.models.models import User

router = APIRouter(tags=["Categories"], prefix="/categories")


@router.get("/", status_code=status.HTTP_200_OK, response_model=CategoriesOut)
def get_all_categories(db: Session = Depends(get_db), page: int = Query(1, ge=1), limit: int = Query(100, ge=1, le=100), search: str | None = Query("")):
    return CategoryService.get_all_categories(db, page, limit, search or "")


@router.get("/{category_id}", status_code=status.HTTP_200_OK, response_model=CategoryOut)
def get_category(category_id: int, db: Session = Depends(get_db)):
    return CategoryService.get_category(db, category_id)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=CategoryOut)
def create_category(category: CategoryCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role not in ("seller", "admin"):
        raise HTTPException(status_code=403, detail="Seller role required")
    return CategoryService.create_category(db, category)


@router.put("/{category_id}", status_code=status.HTTP_200_OK, response_model=CategoryOut)
def update_category(category_id: int, updated_category: CategoryUpdate, current_user: User = Depends(check_admin_role), db: Session = Depends(get_db)):
    return CategoryService.update_category(db, category_id, updated_category)


@router.delete("/{category_id}", status_code=status.HTTP_200_OK, response_model=CategoryOutDelete)
def delete_category(category_id: int, current_user: User = Depends(check_admin_role), db: Session = Depends(get_db)):
    return CategoryService.delete_category(db, category_id)
