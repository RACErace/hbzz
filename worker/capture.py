from __future__ import annotations

import cv2
import numpy as np

from .models import BoundWindowInfo

try:  # pragma: no cover - import guard
    import mss
except Exception as error:  # pragma: no cover - handled at runtime
    mss = None
    _CAPTURE_IMPORT_ERROR = error
else:
    _CAPTURE_IMPORT_ERROR = None


class WindowCapture:
    def __init__(self) -> None:
        if mss is None:
            raise RuntimeError("mss 未安装") from _CAPTURE_IMPORT_ERROR
        self._mss = mss.mss()

    def grab(self, bound: BoundWindowInfo) -> np.ndarray:
        if bound.rect is None:
            raise RuntimeError("窗口矩形不存在")
        monitor = {
            "left": int(bound.rect.x),
            "top": int(bound.rect.y),
            "width": int(bound.rect.width),
            "height": int(bound.rect.height),
        }
        screenshot = self._mss.grab(monitor)
        image = np.array(screenshot)
        return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)

