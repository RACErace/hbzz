from __future__ import annotations

import time
from typing import Iterable

from .matching import all_matching_lines
from .models import BoundWindowInfo, MatchResult, OcrLine

try:  # pragma: no cover - import guard
    import pydirectinput
except Exception as error:  # pragma: no cover - handled at runtime
    pydirectinput = None
    _INPUT_IMPORT_ERROR = error
else:
    _INPUT_IMPORT_ERROR = None
    pydirectinput.FAILSAFE = False
    pydirectinput.PAUSE = 0.05


class InputController:
    def __init__(self) -> None:
        if pydirectinput is None:
            raise RuntimeError("pydirectinput 未安装") from _INPUT_IMPORT_ERROR

    def click_point(self, x: int, y: int, *, pause: float = 0.4) -> None:
        pydirectinput.moveTo(x, y, duration=0.08)
        pydirectinput.click()
        time.sleep(pause)

    def click_center(self, bound: BoundWindowInfo, normalized_x: float, normalized_y: float) -> None:
        if bound.rect is None:
            raise RuntimeError("窗口矩形不存在")
        x = int(bound.rect.x + bound.rect.width * normalized_x)
        y = int(bound.rect.y + bound.rect.height * normalized_y)
        self.click_point(x, y)

    def click_line(self, bound: BoundWindowInfo, line: OcrLine) -> None:
        if bound.rect is None:
            raise RuntimeError("窗口矩形不存在")
        cx, cy = line.center
        self.click_point(bound.rect.x + cx, bound.rect.y + cy)

    def click_matching_text(
        self,
        bound: BoundWindowInfo,
        lines: Iterable[OcrLine],
        targets: Iterable[str],
        threshold: int,
        fallback_hint: tuple[float, float] | None = None,
    ) -> MatchResult | None:
        matches = all_matching_lines(lines, targets, threshold)
        if not matches:
            return None
        
        best_match = None
        if fallback_hint is not None and bound.rect is not None:
            fx = bound.rect.width * fallback_hint[0]
            fy = bound.rect.height * fallback_hint[1]
            best_dist = float("inf")
            for m in matches:
                if m.line is None:
                    continue
                cx, cy = m.line.center
                dist = (cx - fx) ** 2 + (cy - fy) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_match = m
        else:
            best_match = max(matches, key=lambda m: m.score)
            
        if best_match is None or best_match.line is None:
            return None
            
        self.click_line(bound, best_match.line)
        return best_match

