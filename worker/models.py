from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class WindowRect:
    x: int
    y: int
    width: int
    height: int


@dataclass(slots=True)
class BoundWindowInfo:
    handle: int | None
    title: str
    rect: WindowRect | None = None

    def to_payload(self) -> dict[str, Any]:
        payload = asdict(self)
        if self.rect is None:
            payload["rect"] = None
        return payload


@dataclass(slots=True)
class AppConfig:
    excluded_competitors: list[str]
    excluded_affixes: list[str]
    target_environments: list[str]
    theme: str = "dark"
    ocr_device: str = "auto"
    window_title_hint: str = ""
    match_threshold: int = 80

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "AppConfig":
        return cls(
            excluded_competitors=list(payload.get("excludedCompetitors", [])),
            excluded_affixes=list(payload.get("excludedAffixes", [])),
            target_environments=list(payload.get("targetEnvironments", [])),
            theme=str(payload.get("theme", "dark")),
            ocr_device=str(payload.get("ocrDevice", "auto")),
            window_title_hint=str(payload.get("windowTitleHint", "")),
            match_threshold=int(payload.get("matchThreshold", 80)),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "excludedCompetitors": self.excluded_competitors,
            "excludedAffixes": self.excluded_affixes,
            "targetEnvironments": self.target_environments,
            "theme": self.theme,
            "ocrDevice": self.ocr_device,
            "windowTitleHint": self.window_title_hint,
            "matchThreshold": self.match_threshold,
        }


@dataclass(slots=True)
class OcrLine:
    text: str
    score: float
    box: list[list[int]]

    @property
    def center(self) -> tuple[int, int]:
        xs = [point[0] for point in self.box]
        ys = [point[1] for point in self.box]
        return int(sum(xs) / len(xs)), int(sum(ys) / len(ys))


@dataclass(slots=True)
class MatchResult:
    source_text: str
    canonical: str
    score: float
    line: OcrLine | None = None


@dataclass(slots=True)
class RecognizedSnapshot:
    competitors: list[str] = field(default_factory=list)
    affixes: list[str] = field(default_factory=list)
    environments: list[str] = field(default_factory=list)
    raw_texts: list[str] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        return {
            "competitors": self.competitors,
            "affixes": self.affixes,
            "environments": self.environments,
            "rawTexts": self.raw_texts,
        }


@dataclass(slots=True)
class RuntimeSnapshot:
    phase: str = "idle"
    cycles: int = 0
    successes: int = 0
    last_decision: str = "等待开始"
    refreshed: bool = False
    bound_window: BoundWindowInfo | None = None

    def to_payload(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "cycles": self.cycles,
            "successes": self.successes,
            "lastDecision": self.last_decision,
            "refreshed": self.refreshed,
            "boundWindow": None if self.bound_window is None else self.bound_window.to_payload(),
        }

