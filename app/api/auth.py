from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    SESSION_COOKIE,
    SESSION_SECONDS,
    create_session_token,
    hash_password,
    require_api_key,
    verify_password,
)
from app.database.connection import get_db
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=200)


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=200)
    role: str = "employee"


@router.post("/login")
def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if "@" not in payload.email or "." not in payload.email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Indtast en gyldig e-mailadresse.")
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Forkert e-mail eller adgangskode.")
    token = create_session_token(user.id, user.email, user.role)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=SESSION_SECONDS,
        path="/",
    )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
    }


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(key=SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    return {"message": "Du er logget ud."}


@router.get("/me")
def me(
    user: Annotated[dict | None, Depends(require_api_key)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if not user:
        raise HTTPException(status_code=401, detail="Log ind.")
    account = db.get(User, int(user["sub"]))
    if account is None or not account.is_active:
        raise HTTPException(status_code=401, detail="Brugerkontoen er ikke aktiv.")
    return {
        "id": account.id,
        "email": account.email,
        "full_name": account.full_name,
        "role": account.role,
    }


@router.post("/users", status_code=201)
def create_user(
    payload: UserCreate,
    user: Annotated[dict | None, Depends(require_api_key)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if not user or user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Kun administratorer kan oprette medarbejderkonti."
        )
    role = payload.role if payload.role in {"admin", "employee"} else "employee"
    if "@" not in payload.email or "." not in payload.email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Indtast en gyldig e-mailadresse.")
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(
            status_code=409, detail="Der findes allerede en konto med denne e-mail."
        )
    account = User(
        email=email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=role,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return {
        "id": account.id,
        "email": account.email,
        "full_name": account.full_name,
        "role": account.role,
    }


@router.get("/users")
def list_users(
    user: Annotated[dict | None, Depends(require_api_key)],
    db: Annotated[Session, Depends(get_db)],
) -> list[dict]:
    if not user or user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Kun administratorer kan se medarbejderkonti."
        )
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
        }
        for u in db.scalars(select(User).order_by(User.full_name)).all()
    ]
