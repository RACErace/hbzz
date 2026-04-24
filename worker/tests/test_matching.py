from __future__ import annotations

import unittest

from worker.matching import match_choice, normalize_text
from worker.models import OcrLine


class MatchingTests(unittest.TestCase):
    def test_normalize_text_strips_punctuation(self) -> None:
        self.assertEqual(normalize_text("开始「货币战争」"), "开始货币战争")

    def test_match_choice_finds_expected_value(self) -> None:
        match = match_choice("星间旅人邀请", ["黄金时代", "星间旅人邀请"], 80)
        self.assertIsNotNone(match)
        self.assertEqual(match.canonical, "星间旅人邀请")

    def test_match_choice_rejects_low_score(self) -> None:
        match = match_choice("完全无关", ["黄金时代", "星间旅人邀请"], 90)
        self.assertIsNone(match)


if __name__ == "__main__":
    unittest.main()

