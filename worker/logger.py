from __future__ import annotations

import traceback
from typing import Any

from .protocol import JsonLineProtocol


class ProtocolLogger:
    def __init__(self, protocol: JsonLineProtocol) -> None:
        self.protocol = protocol

    def _emit(self, level: str, message: str, **extra: Any) -> None:
        payload: dict[str, Any] = {"level": level, "message": message}
        payload.update(extra)
        self.protocol.send_event("log", payload)

    def info(self, message: str, **extra: Any) -> None:
        self._emit("info", message, **extra)

    def warn(self, message: str, **extra: Any) -> None:
        self._emit("warn", message, **extra)

    def error(self, message: str, **extra: Any) -> None:
        self._emit("error", message, **extra)

    def exception(self, message: str, error: BaseException) -> None:
        self._emit(
            "error",
            message,
            error=str(error),
            traceback="".join(traceback.format_exception(error)),
        )

