from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

from neonboard.config import get_settings
from neonboard.interfaces.api.dependencies import AppContainer, clear_container, set_container
from neonboard.interfaces.api.routes.health import router as health_router
from neonboard.interfaces.api.routes.pipeline import router as pipeline_router
from neonboard.interfaces.api.routes.projects import router as projects_router
from neonboard.interfaces.api.websocket.gestures_ws import router as gestures_ws_router


def _frontend_dir() -> Path:
    return Path(__file__).resolve().parents[4] / "frontend"


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    container = AppContainer.create(settings)
    set_container(container)
    await container.start()
    logger.info("neonboard ready")
    try:
        yield
    finally:
        await container.stop()
        clear_container()
        logger.info("neonboard shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="NeonBoard", version=settings.version, lifespan=_lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    app.include_router(projects_router)
    app.include_router(pipeline_router)
    app.include_router(gestures_ws_router)

    frontend = _frontend_dir()
    if frontend.exists():
        app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")
    return app


app = create_app()


__all__ = ["app", "create_app"]
