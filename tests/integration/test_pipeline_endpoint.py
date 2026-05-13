from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neonboard.config import Settings
from neonboard.interfaces.api.dependencies import AppContainer, clear_container, set_container
from neonboard.interfaces.api.routes.pipeline import router as pipeline_router


@pytest.fixture
def container() -> Iterator[AppContainer]:
    settings = Settings()
    instance = AppContainer.create(settings)
    set_container(instance)
    try:
        yield instance
    finally:
        clear_container()


def _make_app() -> FastAPI:
    app = FastAPI()
    app.include_router(pipeline_router)
    return app


def test_pipeline_status_initial_state(container: AppContainer) -> None:
    app = _make_app()
    with TestClient(app) as client:
        response = client.get("/pipeline/status")
    assert response.status_code == 200
    body = response.json()
    assert body["camera_present"] is False
    assert body["tracker_fps"] == 0.0
    assert body["renderer_fps"] == 0.0
    assert body["video_native_fps"] == 0.0
    assert body["ws_clients_connected"] == 0
    assert body["figures_active"] == 1
    assert body["shapes_recognized_total"] == 0


def test_client_telemetry_post_updates_status(container: AppContainer) -> None:
    app = _make_app()
    with TestClient(app) as client:
        post_response = client.post(
            "/pipeline/client-telemetry",
            json={"renderer_fps": 60.0, "tracker_fps": 58.0, "video_native_fps": 60.0},
        )
        assert post_response.status_code == 200
        assert post_response.json()["status"] == "ok"

        status_response = client.get("/pipeline/status")
    body = status_response.json()
    assert body["renderer_fps"] == 60.0
    assert body["tracker_fps"] == 58.0
    assert body["video_native_fps"] == 60.0
    assert body["last_telemetry_age_ms"] is not None


def test_client_telemetry_rejects_out_of_range(container: AppContainer) -> None:
    app = _make_app()
    with TestClient(app) as client:
        response = client.post("/pipeline/client-telemetry", json={"renderer_fps": -1.0})
    assert response.status_code == 422


def test_client_telemetry_accepts_partial(container: AppContainer) -> None:
    app = _make_app()
    with TestClient(app) as client:
        client.post("/pipeline/client-telemetry", json={"renderer_fps": 60.0})
        response = client.get("/pipeline/status")
    body = response.json()
    assert body["renderer_fps"] == 60.0
    assert body["tracker_fps"] == 0.0
