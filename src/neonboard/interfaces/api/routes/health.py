from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from neonboard.config import get_settings


class HealthStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    version: str


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
async def health() -> HealthStatus:
    settings = get_settings()
    return HealthStatus(status="ok", version=settings.version)


__all__ = ["router", "HealthStatus"]
