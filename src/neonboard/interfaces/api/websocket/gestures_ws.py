from __future__ import annotations

import asyncio
import json
from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from neonboard.domain.events import (
    FigureUpdatedEvent,
    ShapeRecognizedEvent,
)
from neonboard.interfaces.api.dependencies import (
    get_event_bus,
    get_figure_service,
    get_ws_clients,
)

router = APIRouter()

_FORWARDED_TYPES = (ShapeRecognizedEvent, FigureUpdatedEvent)


@router.websocket("/ws/gestures")
async def gestures_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    ws_clients = get_ws_clients()
    figure_service = get_figure_service()
    event_bus = get_event_bus()
    ws_clients.increment()

    async def recv_loop() -> None:
        with suppress(WebSocketDisconnect, ConnectionResetError, asyncio.CancelledError):
            while True:
                text = await websocket.receive_text()
                try:
                    raw = json.loads(text)
                except json.JSONDecodeError as exc:
                    logger.debug(f"ws | invalid json: {exc}")
                    continue
                await figure_service.apply_event(raw)

    async def send_loop() -> None:
        queue = await event_bus.subscribe()
        try:
            with suppress(
                WebSocketDisconnect, ConnectionResetError, asyncio.CancelledError
            ):
                while True:
                    event = await queue.get()
                    if not isinstance(event, _FORWARDED_TYPES):
                        continue
                    try:
                        await websocket.send_text(event.model_dump_json())
                    except (WebSocketDisconnect, ConnectionResetError):
                        return
        finally:
            await event_bus.unsubscribe(queue)

    try:
        await asyncio.gather(recv_loop(), send_loop(), return_exceptions=True)
    finally:
        ws_clients.decrement()
        with suppress(
            WebSocketDisconnect, ConnectionResetError, asyncio.CancelledError, RuntimeError
        ):
            await websocket.close()


__all__ = ["router"]
