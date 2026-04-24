from __future__ import annotations

import re
from collections import OrderedDict
from difflib import SequenceMatcher
from typing import Iterable

try:
    from rapidfuzz import fuzz, process
except Exception:  # pragma: no cover - fallback when rapidfuzz is unavailable
    fuzz = None
    process = None

from .models import MatchResult, OcrLine

_PUNCTUATION_RE = re.compile(r"[\s·:：,，。、“”\"'`~!@#$%^&*()（）\[\]【】{}<>《》|\\/]+")


def normalize_text(text: str) -> str:
    normalized = _PUNCTUATION_RE.sub("", text)
    normalized = normalized.replace("「", "").replace("」", "")
    normalized = normalized.replace("1-", "").replace("-1", "")
    return normalized.lower()


def _score(left: str, right: str) -> float:
    if fuzz is not None:
        return float(fuzz.WRatio(left, right))
    return SequenceMatcher(a=left, b=right).ratio() * 100.0


def match_choice(text: str, choices: Iterable[str], threshold: int) -> MatchResult | None:
    source = normalize_text(text)
    normalized_choices = {choice: normalize_text(choice) for choice in choices}
    if not source:
        return None

    if process is not None:
        matched = process.extractOne(
            source,
            normalized_choices,
            scorer=fuzz.WRatio,
            processor=None,
        )
        if matched is None:
            return None
        _, score, canonical = matched
        if score < threshold:
            return None
        return MatchResult(source_text=text, canonical=str(canonical), score=float(score))

    best_choice = None
    best_score = -1.0
    for canonical, normalized in normalized_choices.items():
        score = _score(source, normalized)
        if score > best_score:
            best_choice = canonical
            best_score = score
    if best_choice is None or best_score < threshold:
        return None
    return MatchResult(source_text=text, canonical=best_choice, score=best_score)


def match_lines(
    lines: Iterable[OcrLine],
    choices: Iterable[str],
    threshold: int,
) -> list[MatchResult]:
    ordered: "OrderedDict[str, MatchResult]" = OrderedDict()
    choice_list = list(choices)
    for line in lines:
      result = match_choice(line.text, choice_list, threshold)
      if result is None:
          continue
      result.line = line
      existing = ordered.get(result.canonical)
      if existing is None or result.score > existing.score:
          ordered[result.canonical] = result
    return list(ordered.values())


def all_matching_lines(
    lines: Iterable[OcrLine],
    targets: Iterable[str],
    threshold: int,
) -> list[MatchResult]:
    matches: list[MatchResult] = []
    target_list = list(targets)
    for line in lines:
        result = match_choice(line.text, target_list, threshold)
        if result is not None:
            result.line = line
            matches.append(result)
    return matches

def first_matching_line(
    lines: Iterable[OcrLine],
    targets: Iterable[str],
    threshold: int,
) -> MatchResult | None:
    matches = match_lines(lines, targets, threshold)
    if not matches:
        return None
    return max(matches, key=lambda item: item.score)

