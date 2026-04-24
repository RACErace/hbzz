from __future__ import annotations

from dataclasses import dataclass

from .matching import match_lines, normalize_text
from .models import OcrLine, RecognizedSnapshot


@dataclass(slots=True)
class ScreenState:
    stage: str
    lines: list[OcrLine]

    @property
    def texts(self) -> list[str]:
        return [line.text for line in self.lines]


def _contains(normalized_texts: set[str], *candidates: str) -> bool:
    return any(normalize_text(candidate) in normalized_texts for candidate in candidates)


def classify_stage(lines: list[OcrLine]) -> str:
    normalized_texts = {normalize_text(line.text) for line in lines}
    if _contains(normalized_texts, "返回货币战争"):
        return "settlement-final"
    if _contains(normalized_texts, "对局未完成", "下一页"):
        return "settlement-summary"
    if _contains(normalized_texts, "挑战失败"):
        return "battle-failed"
    if _contains(normalized_texts, "放弃并结算"):
        return "abort-prompt"
    if _contains(normalized_texts, "购买经验", "出战"):
        return "battle"
    if _contains(normalized_texts, "投资环境", "确认"):
        return "environments"
    if _contains(normalized_texts, "点击空白处继续"):
        return "tutorial"
    if _contains(normalized_texts, "阵营"):
        return "rivals"
    if _contains(normalized_texts, "开始对局", "词缀数量"):
        return "difficulty"
    if _contains(normalized_texts, "进入标准博弈"):
        return "mode-select"
    if _contains(normalized_texts, "晋升等级", "创业指南"):
        return "home"
    return "unknown"


def parse_rivals(
    lines: list[OcrLine],
    catalog: dict[str, list[str]],
    threshold: int,
) -> RecognizedSnapshot:
    competitors = [match.canonical for match in match_lines(lines, catalog["competitors"], threshold)]
    affixes = [match.canonical for match in match_lines(lines, catalog["affixes"], threshold)]
    environments = [match.canonical for match in match_lines(lines, catalog["environments"], threshold)]
    return RecognizedSnapshot(
        competitors=competitors[:3],
        affixes=affixes[:4],
        environments=environments[:3],
        raw_texts=[line.text for line in lines],
    )

