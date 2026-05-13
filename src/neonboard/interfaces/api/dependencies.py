from __future__ import annotations

import asyncio
from contextlib import suppress
from uuid import uuid4

from loguru import logger

from neonboard.application.services.event_bus import EventBus
from neonboard.application.services.figure_service import FigureService
from neonboard.application.services.renderer_telemetry import ClientTelemetry
from neonboard.application.services.ws_clients import WsClientsTracker
from neonboard.application.use_cases.stream_gestures import StreamGesturesUseCase
from neonboard.config import Settings
from neonboard.infrastructure.ai.placeholder_mesh_generator import PlaceholderMeshGenerator
from neonboard.infrastructure.persistence.in_memory_project_repository import (
    InMemoryProjectRepository,
)


class AppContainer:
    def __init__(
        self,
        settings: Settings,
        event_bus: EventBus,
        repository: InMemoryProjectRepository,
        mesh_generator: PlaceholderMeshGenerator,
        client_telemetry: ClientTelemetry,
        ws_clients: WsClientsTracker,
    ) -> None:
        self._settings = settings
        self._event_bus = event_bus
        self._repository = repository
        self._mesh_generator = mesh_generator
        self._client_telemetry = client_telemetry
        self._ws_clients = ws_clients
        self._figure_service = FigureService(
            event_bus,
            figure_id=uuid4(),
            recognition_debounce_ms=settings.shape_recognition_debounce_ms,
        )
        self._loop: asyncio.AbstractEventLoop | None = None

    @classmethod
    def create(cls, settings: Settings) -> AppContainer:
        return cls(
            settings=settings,
            event_bus=EventBus(),
            repository=InMemoryProjectRepository(),
            mesh_generator=PlaceholderMeshGenerator(),
            client_telemetry=ClientTelemetry(),
            ws_clients=WsClientsTracker(),
        )

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        await self._figure_service.start()
        logger.info(
            f"neonboard | pipeline ready event_bus=ok figure_service=ok "
            f"shape_recognition_debounce_ms={self._settings.shape_recognition_debounce_ms}"
        )

    async def stop(self) -> None:
        with suppress(Exception):
            await self._figure_service.stop()

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def event_bus(self) -> EventBus:
        return self._event_bus

    @property
    def repository(self) -> InMemoryProjectRepository:
        return self._repository

    @property
    def mesh_generator(self) -> PlaceholderMeshGenerator:
        return self._mesh_generator

    @property
    def client_telemetry(self) -> ClientTelemetry:
        return self._client_telemetry

    @property
    def ws_clients(self) -> WsClientsTracker:
        return self._ws_clients

    @property
    def figure_service(self) -> FigureService:
        return self._figure_service

    def stream_use_case(self) -> StreamGesturesUseCase:
        return StreamGesturesUseCase(self._event_bus)


_container: AppContainer | None = None


def set_container(container: AppContainer) -> None:
    global _container
    _container = container


def clear_container() -> None:
    global _container
    _container = None


def get_container() -> AppContainer:
    if _container is None:
        raise RuntimeError("AppContainer not initialized")
    return _container


def get_event_bus() -> EventBus:
    return get_container().event_bus


def get_repository() -> InMemoryProjectRepository:
    return get_container().repository


def get_stream_use_case() -> StreamGesturesUseCase:
    return get_container().stream_use_case()


def get_client_telemetry() -> ClientTelemetry:
    return get_container().client_telemetry


def get_ws_clients() -> WsClientsTracker:
    return get_container().ws_clients


def get_figure_service() -> FigureService:
    return get_container().figure_service


__all__ = [
    "AppContainer",
    "set_container",
    "clear_container",
    "get_container",
    "get_event_bus",
    "get_repository",
    "get_stream_use_case",
    "get_client_telemetry",
    "get_ws_clients",
    "get_figure_service",
]
