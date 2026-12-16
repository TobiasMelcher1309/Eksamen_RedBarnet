from fastapi import FastAPI

from app.api.churn import router as churn_router
from app.api.donors import router as donors_router
from app.api.health import router as health_router
from app.api.workflow import router as workflow_router
from app.core.config import settings

app = FastAPI(title=settings.app_name, version=settings.app_version)
app.include_router(health_router)
app.include_router(donors_router)
app.include_router(churn_router)
app.include_router(workflow_router)
