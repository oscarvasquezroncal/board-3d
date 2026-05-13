from __future__ import annotations

import time


class ClientTelemetry:
    def __init__(self) -> None:
        self._renderer_fps: float = 0.0
        self._tracker_fps: float = 0.0
        self._video_native_fps: float = 0.0
        self._last_report_ts_s: float | None = None

    def report(
        self,
        renderer_fps: float | None = None,
        tracker_fps: float | None = None,
        video_native_fps: float | None = None,
    ) -> None:
        if renderer_fps is not None:
            self._renderer_fps = max(0.0, float(renderer_fps))
        if tracker_fps is not None:
            self._tracker_fps = max(0.0, float(tracker_fps))
        if video_native_fps is not None:
            self._video_native_fps = max(0.0, float(video_native_fps))
        self._last_report_ts_s = time.perf_counter()

    @property
    def renderer_fps(self) -> float:
        return self._renderer_fps

    @property
    def tracker_fps(self) -> float:
        return self._tracker_fps

    @property
    def video_native_fps(self) -> float:
        return self._video_native_fps

    @property
    def fps(self) -> float:
        return self._renderer_fps

    @property
    def last_report_age_ms(self) -> float | None:
        if self._last_report_ts_s is None:
            return None
        return (time.perf_counter() - self._last_report_ts_s) * 1000.0


RendererTelemetry = ClientTelemetry


__all__ = ["ClientTelemetry", "RendererTelemetry"]
