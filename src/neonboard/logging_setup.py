from __future__ import annotations

import sys

from loguru import logger

from neonboard.config import Settings


def configure_logging(settings: Settings) -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log_level,
        colorize=True,
        enqueue=True,
        backtrace=False,
        diagnose=False,
        format=(
            "<green>{time:HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        ),
    )
    settings.log_path.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
        str(settings.log_path),
        level="DEBUG",
        serialize=True,
        rotation="10 MB",
        retention="7 days",
        enqueue=True,
        backtrace=True,
        diagnose=False,
    )


__all__ = ["configure_logging"]
