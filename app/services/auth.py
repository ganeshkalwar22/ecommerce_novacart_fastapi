from fastapi import HTTPException, Depends, status, BackgroundTasks
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.models.models import User, PasswordResetToken
from app.core.security import verify_password, get_user_token, get_token_payload, get_password_hash
from app.core.config import settings
from app.utils.responses import ResponseHandler
from app.schemas.auth import Signup
from app.services.email import send_email, registration_email, password_reset_email, password_changed_email


class AuthService:
    @staticmethod
    async def login(user_credentials: OAuth2PasswordRequestForm, db: Session):
        user = db.query(User).filter(User.username == user_credentials.username).first()
        if not user or not verify_password(user_credentials.password, user.password):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Credentials")
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account is inactive")
        return await get_user_token(id=user.id, role=user.role)

    @staticmethod
    async def signup(db: Session, user: Signup, background_tasks: BackgroundTasks):
        if db.query(User).filter(User.username == user.username).first():
            raise HTTPException(status_code=409, detail="Username already exists")
        if db.query(User).filter(User.email == user.email).first():
            raise HTTPException(status_code=409, detail="Email already exists")

        db_user = User(
            username=user.username,
            email=user.email,
            password=get_password_hash(user.password),
            full_name=user.full_name,
            role=user.role,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)

        subject, body, html = registration_email(db_user)
        background_tasks.add_task(send_email, db_user.email, subject, body, html)
        return ResponseHandler.create_success(db_user.username, db_user.id, db_user)

    @staticmethod
    async def get_refresh_token(token, db):
        payload = get_token_payload(token)
        user_id = payload.get("id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        return await get_user_token(id=user.id, refresh_token=token, role=user.role)


    @staticmethod
    async def forgot_password(db: Session, email: str, background_tasks: BackgroundTasks):
        # Always return the same response to avoid leaking whether an account exists.
        user = db.query(User).filter(User.email == str(email).lower()).first()
        if user and user.is_active:
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
            db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None)).update({"used_at": datetime.now(timezone.utc)})
            reset = PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=datetime.now(timezone.utc) + timedelta(minutes=30))
            db.add(reset)
            db.commit()
            reset_url = f"{settings.frontend_base_url.rstrip('/')}/?reset_token={raw_token}"
            subject, body, html = password_reset_email(user, reset_url)
            background_tasks.add_task(send_email, user.email, subject, body, html)
        return {"message": "If an account with that email exists, a password reset link has been sent."}

    @staticmethod
    async def reset_password(db: Session, raw_token: str, new_password: str, background_tasks: BackgroundTasks):
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        reset = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash, PasswordResetToken.used_at.is_(None)).first()
        now = datetime.now(timezone.utc)
        if not reset or reset.expires_at <= now:
            raise HTTPException(status_code=400, detail="Reset link is invalid or expired")
        user = db.query(User).filter(User.id == reset.user_id, User.is_active.is_(True)).first()
        if not user:
            raise HTTPException(status_code=400, detail="Account is unavailable")
        user.password = get_password_hash(new_password)
        reset.used_at = now
        db.commit()
        subject, body, html = password_changed_email(user)
        background_tasks.add_task(send_email, user.email, subject, body, html)
        return {"message": "Password reset successfully. You can now sign in."}
