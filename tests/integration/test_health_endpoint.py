from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neonboard.interfaces.api.routes.health import router as health_router


@pytest.fixture
def health_app() -> FastAPI:
    app = FastAPI()
    app.include_router(health_router)
    return app


def test_health_returns_ok(health_app: FastAPI) -> None:
    with TestClient(health_app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "version" in body


def test_health_version_matches_settings(health_app: FastAPI) -> None:
    from neonboard.config import get_settings

    with TestClient(health_app) as client:
        response = client.get("/health")
        assert response.json()["version"] == get_settings().version
