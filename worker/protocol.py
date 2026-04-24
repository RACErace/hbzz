from __future__ import annotations

import json
import sys
import threading
from collections.abc import Iterator
from typing import Any


class JsonLineProtocol:
    def __init__(self) -> None:
        self._lock = threading.Lock()

    def _write(self, payload: dict[str, Any]) -> None:
        serialized = json.dumps(payload, ensure_ascii=False)
        with self._lock:
            sys.stdout.write(serialized + "\n")
            sys.stdout.flush()

    def send_event(self, event_type: str, payload: Any) -> None:
        self._write(
            {
                "type": event_type,
                "payload": payload,
                "timestamp": __import__("datetime").datetime.utcnow().isoformat() + "Z",
            }
        )

    def send_response(
        self,
        *,
        message_type: str,
        request_id: str,
        ok: bool,
        payload: Any = None,
        error: str | None = None,
    ) -> None:
        data: dict[str, Any] = {
          "type": message_type,
          "requestId": request_id,
          "ok": ok,
        }
        if payload is not None:
            data["payload"] = payload
        if error is not None:
            data["error"] = error
        self._write(data)

    def iter_requests(self) -> Iterator[dict[str, Any]]:
        for line in sys.stdin:
            stripped = line.strip()
            if not stripped:
                continue
            yield json.loads(stripped)

