from __future__ import annotations

import threading
import time

import httpx
import uvicorn
import webview
from loguru import logger
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.spinner import Spinner
from rich.text import Text

from neonboard.config import Settings, get_settings


def _screen_size() -> tuple[int, int]:
    try:
        from screeninfo import get_monitors

        monitors = get_monitors()
        if not monitors:
            return (1280, 720)
        primary = next((m for m in monitors if getattr(m, "is_primary", False)), monitors[0])
        return (int(primary.width), int(primary.height))
    except Exception as exc:
        logger.warning(f"launcher | screeninfo unavailable: {exc}")
        return (1280, 720)


class Launcher:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._console = Console()
        self._server: uvicorn.Server | None = None
        self._server_thread: threading.Thread | None = None

    def run(self) -> None:
        self._banner()
        self._start_server()
        if not self._wait_until_healthy():
            self._console.print("[red]server health check timed out[/red]")
            self._shutdown()
            return
        self._open_window()
        self._shutdown()

    def _banner(self) -> None:
        text = Text()
        text.append("  NeonBoard  ", style="bold black on cyan")
        text.append("\n\n")
        text.append(f"  v{self._settings.version}  ", style="dim")
        text.append("\n")
        text.append("  AR Whiteboard at 60 fps", style="magenta")
        self._console.print(Panel.fit(text, border_style="cyan", padding=(1, 4)))

    def _start_server(self) -> None:
        config = uvicorn.Config(
            "neonboard.interfaces.api.app:app",
            host=self._settings.host,
            port=self._settings.port,
            log_level=self._settings.log_level.lower(),
            access_log=False,
            ws="websockets",
        )
        self._server = uvicorn.Server(config)
        self._server_thread = threading.Thread(
            target=self._server.run,
            daemon=True,
            name="UvicornServer",
        )
        self._server_thread.start()

    def _wait_until_healthy(self, attempts: int = 100, interval_s: float = 0.2) -> bool:
        url = f"http://{self._settings.host}:{self._settings.port}/health"
        spinner = Spinner("dots", text="[cyan]starting server...[/cyan]")
        with Live(spinner, console=self._console, refresh_per_second=12):
            for _ in range(attempts):
                try:
                    response = httpx.get(url, timeout=0.5)
                    if response.status_code == 200:
                        return True
                except Exception:
                    pass
                time.sleep(interval_s)
        return False

    def _open_window(self) -> None:
        url = f"http://{self._settings.host}:{self._settings.port}/"
        screen_w, screen_h = _screen_size()
        fullscreen = self._settings.fullscreen
        bg = f"{chr(35)}000000"

        if fullscreen:
            window = webview.create_window(
                title="NeonBoard",
                url=url,
                fullscreen=True,
                frameless=False,
                background_color=bg,
                easy_drag=False,
            )
        else:
            window = webview.create_window(
                title="NeonBoard",
                url=url,
                width=screen_w,
                height=screen_h,
                fullscreen=False,
                frameless=False,
                background_color=bg,
                easy_drag=False,
            )

        logger.info(
            f"neonboard | window fullscreen={fullscreen} size={screen_w}x{screen_h} refresh=60"
        )
        self._console.print(
            f"[green]window -> {url} fullscreen={fullscreen} size={screen_w}x{screen_h}[/green]"
        )

        def _on_loaded() -> None:
            try:
                win_w = int(window.width)
                win_h = int(window.height)
                if not fullscreen and (win_w < screen_w or win_h < screen_h):
                    logger.info(
                        f"launcher | resizing window {win_w}x{win_h} -> {screen_w}x{screen_h}"
                    )
                    try:
                        window.resize(screen_w, screen_h)
                    except Exception as exc:
                        logger.debug(f"launcher | resize failed: {exc}")
                logger.info(
                    f"neonboard | window loaded width={win_w} height={win_h}"
                )
            except Exception as exc:
                logger.debug(f"launcher | window dimension fetch failed: {exc}")

        try:
            window.events.loaded += _on_loaded
        except Exception as exc:
            logger.debug(f"launcher | loaded event hook failed: {exc}")

        webview.start(http_server=False, debug=False)

    def _shutdown(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._server_thread is not None:
            self._server_thread.join(timeout=3.0)
            self._server_thread = None
        logger.info("launcher shutdown complete")


def main() -> None:
    Launcher().run()


__all__ = ["Launcher", "main"]
