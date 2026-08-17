from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Literal


class UserCreate(BaseModel):
    full_name: str
    username: str
    email: EmailStr
    password: str
    role: Literal["buyer", "seller"] = "buyer"


class UserUpdate(BaseModel):
    full_name: str
    username: str
    email: EmailStr


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool


class UserOut(BaseModel):
    message: str
    data: UserPublic


class UsersOut(BaseModel):
    message: str
    data: list[UserPublic]


class UserOutDelete(UserOut):
    pass
