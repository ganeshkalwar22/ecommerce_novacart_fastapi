from fastapi import APIRouter, Depends, Query, status
from app.db.database import get_db
from app.services.users import UserService
from sqlalchemy.orm import Session
from app.schemas.users import UserCreate, UserOut, UsersOut, UserOutDelete, UserUpdate
from app.core.security import check_admin_role
from app.models.models import User

router = APIRouter(tags=["Users"], prefix="/users")


@router.get("/", status_code=status.HTTP_200_OK, response_model=UsersOut)
def get_all_users(db: Session = Depends(get_db), page: int = Query(1, ge=1), limit: int = Query(100, ge=1, le=100), search: str | None = Query(""), role: str | None = Query(None), current_user: User = Depends(check_admin_role)):
    return UserService.get_all_users(db, page, limit, search or "", role)


@router.get("/{user_id}", status_code=status.HTTP_200_OK, response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(check_admin_role)):
    return UserService.get_user(db, user_id)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def create_user(user: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(check_admin_role)):
    return UserService.create_user(db, user)


@router.put("/{user_id}", status_code=status.HTTP_200_OK, response_model=UserOut)
def update_user(user_id: int, updated_user: UserUpdate, db: Session = Depends(get_db), current_user: User = Depends(check_admin_role)):
    return UserService.update_user(db, user_id, updated_user)


@router.delete("/{user_id}", status_code=status.HTTP_200_OK, response_model=UserOutDelete)
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(check_admin_role)):
    return UserService.delete_user(db, user_id)
