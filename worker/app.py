from __future__ import annotations

from typing import Any

from .automation import AutomationRunner
from .logger import ProtocolLogger
from .protocol import JsonLineProtocol


def dispatch_request(runner: AutomationRunner, request: dict[str, Any]) -> Any:
    request_type = request["type"]
    payload = request.get("payload") or {}
    if request_type == "ping":
        runner.ping()
        return {"alive": True}
    if request_type == "bindWindow":
        title_hint = str(payload.get("titleHint", ""))
        ocr_device = str(payload.get("ocrDevice", "auto"))
        return runner.bind_current_window(title_hint, ocr_device).to_payload()
    if request_type == "start":
        runner.start(payload)
        return {"started": True}
    if request_type == "pause":
        runner.pause()
        return {"paused": True}
    if request_type == "resume":
        runner.resume()
        return {"resumed": True}
    if request_type == "stop":
        runner.stop()
        return {"stopped": True}
    raise ValueError(f"Unknown request type: {request_type}")


def main() -> None:
    protocol = JsonLineProtocol()
    logger = ProtocolLogger(protocol)
    runner = AutomationRunner(protocol, logger)

    logger.info("HBZZ worker 已启动")
    for request in protocol.iter_requests():
        request_id = str(request.get("requestId"))
        message_type = str(request.get("type"))
        try:
            payload = dispatch_request(runner, request)
            protocol.send_response(
                message_type=message_type,
                request_id=request_id,
                ok=True,
                payload=payload,
            )
        except Exception as error:  # noqa: BLE001
            logger.exception(f"处理请求失败: {message_type}", error)
            protocol.send_response(
                message_type=message_type,
                request_id=request_id,
                ok=False,
                error=str(error),
            )


if __name__ == "__main__":
    main()
