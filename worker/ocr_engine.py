from __future__ import annotations

from typing import Any

import numpy as np

from .logger import ProtocolLogger
from .models import OcrLine


class OcrEngine:
    def __init__(self, device_preference: str, logger: ProtocolLogger) -> None:
        from paddleocr import PaddleOCR

        self.logger = logger
        preferred = "gpu" if device_preference in {"gpu", "auto"} else "cpu"
        self.device = preferred
        try:
            self.engine = PaddleOCR(
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
                device=preferred,
            )
            self.logger.info("PaddleOCR 初始化完成", device=preferred)
        except Exception as error:
            if preferred == "gpu":
                self.logger.warn("GPU OCR 初始化失败，回退 CPU", error=str(error))
                self.device = "cpu"
                self.engine = PaddleOCR(
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False,
                    device="cpu",
                )
            else:
                raise

    def warm_up(self, image: np.ndarray | None = None) -> None:
        if image is None:
            image = np.zeros((64, 64, 3), dtype=np.uint8)
        self.engine.predict(image)

    def read(self, image: np.ndarray) -> list[OcrLine]:
        result = self.engine.predict(image)
        if not result:
            return []
        page: dict[str, Any] = result[0]
        texts = page.get("rec_texts", [])
        scores = page.get("rec_scores", [])
        polygons = page.get("rec_polys", [])
        lines: list[OcrLine] = []
        for text, score, polygon in zip(texts, scores, polygons, strict=False):
            if not text or float(score) < 0.35:
                continue
            box = [[int(point[0]), int(point[1])] for point in polygon.tolist()]
            lines.append(OcrLine(text=str(text).strip(), score=float(score), box=box))
        return lines
