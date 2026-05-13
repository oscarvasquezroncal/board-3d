from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from neonboard.interfaces.api.dependencies import (
    get_client_telemetry,
    get_figure_service,
    get_ws_clients,
)

router = APIRouter(tags=["pipeline"])


class PipelineStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    camera_present: bool
    tracker_fps: float
    renderer_fps: float
    video_native_fps: float
    ws_clients_connected: int
    figures_active: int
    shapes_recognized_total: int
    last_telemetry_age_ms: float | None


class ClientTelemetryReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    renderer_fps: float | None = Field(default=None, ge=0.0, le=600.0)
    tracker_fps: float | None = Field(default=None, ge=0.0, le=600.0)
    video_native_fps: float | None = Field(default=None, ge=0.0, le=600.0)


class TelemetryAck(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str


@router.get("/pipeline/status", response_model=PipelineStatus)
async def pipeline_status() -> PipelineStatus:
    telemetry = get_client_telemetry()
    ws_clients = get_ws_clients()
    figure_service = get_figure_service()
    return PipelineStatus(
        camera_present=ws_clients.count > 0,
        tracker_fps=telemetry.tracker_fps,
        renderer_fps=telemetry.renderer_fps,
        video_native_fps=telemetry.video_native_fps,
        ws_clients_connected=ws_clients.count,
        figures_active=1,
        shapes_recognized_total=figure_service.shapes_recognized_total,
        last_telemetry_age_ms=telemetry.last_report_age_ms,
    )


@router.post("/pipeline/client-telemetry", response_model=TelemetryAck)
async def report_client_telemetry(report: ClientTelemetryReport) -> TelemetryAck:
    get_client_telemetry().report(
        renderer_fps=report.renderer_fps,
        tracker_fps=report.tracker_fps,
        video_native_fps=report.video_native_fps,
    )
    return TelemetryAck(status="ok")


__all__ = [
    "router",
    "PipelineStatus",
    "ClientTelemetryReport",
    "TelemetryAck",
]
