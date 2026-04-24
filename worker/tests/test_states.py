from __future__ import annotations

import unittest

from worker.models import OcrLine
from worker.states import classify_stage, parse_rivals


def make_line(text: str) -> OcrLine:
    return OcrLine(text=text, score=0.99, box=[[0, 0], [10, 0], [10, 10], [0, 10]])


class StateClassifierTests(unittest.TestCase):
    def test_classify_rivals_stage(self) -> None:
        stage = classify_stage([make_line("本场对局首领"), make_line("敌人难度")])
        self.assertEqual(stage, "rivals")

    def test_classify_environment_stage(self) -> None:
        stage = classify_stage([make_line("投资环境"), make_line("确认")])
        self.assertEqual(stage, "environments")

    def test_parse_rivals_extracts_catalog_matches(self) -> None:
        catalog = {
            "competitors": ["猎星资本", "深穹智械科技"],
            "affixes": ["后台熄火", "永久创伤"],
            "environments": ["黄金时代", "二手市场"],
        }
        recognized = parse_rivals(
            [
                make_line("猎星资本"),
                make_line("后台熄火"),
                make_line("黄金时代"),
            ],
            catalog,
            80,
        )
        self.assertEqual(recognized.competitors, ["猎星资本"])
        self.assertEqual(recognized.affixes, ["后台熄火"])
        self.assertEqual(recognized.environments, ["黄金时代"])


if __name__ == "__main__":
    unittest.main()

