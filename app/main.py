from fastapi import FastAPI
from sqlalchemy import select

from app import models  # noqa: F401
from app.api.auth import router as auth_router
from app.api.churn import router as churn_router
from app.api.donors import router as donors_router
from app.api.health import router as health_router
from app.api.workflow import router as workflow_router
from app.core.config import settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.connection import SessionLocal, engine
from app.models.user import User

app = FastAPI(title=settings.app_name, version=settings.app_version)


@app.on_event("startup")
def initialize_authentication() -> None:
    """Create newly introduced tables and bootstrap the first admin if configured."""
    Base.metadata.create_all(bind=engine)
    if not settings.admin_email or not settings.admin_password:
        return
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == settings.admin_email))
        if existing is None:
            db.add(
                User(
                    email=settings.admin_email,
                    full_name=settings.admin_name,
                    password_hash=hash_password(settings.admin_password),
                    role="admin",
                )
            )
            db.commit()


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(donors_router)
app.include_router(churn_router)
app.include_router(workflow_router)
