from __future__ import annotations

import os
import unittest
from pathlib import Path

import cv2

from worker.ocr_engine import OcrEngine
from worker.logger import ProtocolLogger
from worker.models import OcrLine
from worker.protocol import JsonLineProtocol
from worker.resources import get_resource_root
from worker.states import classify_stage, parse_rivals


RUN_OCR_FIXTURES = os.environ.get("HBZZ_RUN_OCR_TESTS") == "1"


@unittest.skipUnless(RUN_OCR_FIXTURES, "Set HBZZ_RUN_OCR_TESTS=1 to run OCR fixture tests")
class OcrFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ocr = OcrEngine("gpu", ProtocolLogger(JsonLineProtocol()))

    def _read_fixture(self, name: str) -> list[OcrLine]:
        image_path = get_resource_root() / "reference" / name
        image = cv2.imread(str(image_path))
        return self.ocr.read(image)

    def test_rivals_fixture(self) -> None:
        lines = self._read_fixture("04.png")
        recognized = parse_rivals(
            lines,
            {
                "competitors": ["猎星资本", "深穹智械科技", "火花网络传媒"],
                "affixes": ["第二位面强化", "后台熄火", "永久创伤", "战个痛快"],
                "environments": [],
            },
            80,
        )
        self.assertIn("猎星资本", recognized.competitors)
        self.assertIn("后台熄火", recognized.affixes)
        self.assertEqual(classify_stage(lines), "rivals")

    def test_environment_fixture(self) -> None:
        lines = self._read_fixture("06.png")
        recognized = parse_rivals(
            lines,
            {
                "competitors": [],
                "affixes": [],
                "environments": ["击破邀请", "星间旅人邀请", "人才引进"],
            },
            80,
        )
        self.assertIn("击破邀请", recognized.environments)
        self.assertEqual(classify_stage(lines), "environments")


if __name__ == "__main__":
    unittest.main()

