from __future__ import annotations

from pathlib import Path
import sys
from typing import Callable

from loguru import logger


def configure_logger(output_dir: Path, gui_sink: Callable[[str], None] | None = None):
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.remove()

    log_format = "[{time:HH:mm:ss}] {message}"
    if sys.stderr is not None:
        logger.add(sys.stderr, level="INFO", format=log_format, colorize=False)
    logger.add(
        output_dir / "execucao.log",
        level="INFO",
        format=log_format,
        encoding="utf-8",
        rotation="2 MB",
        retention=10,
    )

    if gui_sink is not None:
        logger.add(
            lambda message: gui_sink(str(message)),
            level="INFO",
            format=log_format,
            colorize=False,
        )

    return logger
