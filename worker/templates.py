from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .resources import get_resource_root, load_template_manifest


@dataclass(slots=True)
class TemplateMatch:
    x: int
    y: int
    score: float


class TemplateMatcher:
    def __init__(self) -> None:
        self._manifest = load_template_manifest()
        self._reference_resolution = tuple(self._manifest["referenceResolution"])
        self._cache: dict[str, np.ndarray] = {}

    def _load_template(self, name: str) -> np.ndarray:
        if name in self._cache:
            return self._cache[name]
        spec: dict[str, Any] = self._manifest["templates"][name]
        source_path = get_resource_root() / spec["source"]
        image = cv2.imread(str(source_path))
        if image is None:
            raise RuntimeError(f"无法读取模板源图像: {source_path}")
        x, y, width, height = spec["crop"]
        template = image[y : y + height, x : x + width]
        self._cache[name] = template
        return template

    def match(self, image: np.ndarray, name: str) -> TemplateMatch | None:
        spec: dict[str, Any] = self._manifest["templates"][name]
        template = self._load_template(name)
        search_region = spec.get("searchRegion", [0, 0, 1, 1])
        left = int(image.shape[1] * float(search_region[0]))
        top = int(image.shape[0] * float(search_region[1]))
        right = int(image.shape[1] * float(search_region[2]))
        bottom = int(image.shape[0] * float(search_region[3]))
        search = image[top:bottom, left:right]
        if search.size == 0:
            return None
        result = cv2.matchTemplate(search, template, cv2.TM_CCOEFF_NORMED)
        _, max_score, _, max_loc = cv2.minMaxLoc(result)
        if max_score < float(spec.get("threshold", 0.8)):
            return None
        return TemplateMatch(
            x=left + max_loc[0] + template.shape[1] // 2,
            y=top + max_loc[1] + template.shape[0] // 2,
            score=float(max_score),
        )

