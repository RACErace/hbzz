from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

from worker.automation import AutomationRunner
from worker.models import BoundWindowInfo, WindowRect


class AutomationRunnerOcrLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.protocol = Mock()
        self.logger = Mock()
        self.bound_window = BoundWindowInfo(
            handle=1,
            title="崩坏：星穹铁道",
            rect=WindowRect(x=0, y=0, width=2560, height=1440),
        )
        self.window_manager = Mock()
        self.window_manager.bind_window.return_value = self.bound_window
        self.capture = Mock()
        self.capture.grab.return_value = object()
        self.inputs = Mock()

        self.patches = [
            patch(
                "worker.automation.load_catalog",
                return_value={"competitors": [], "affixes": [], "environments": []},
            ),
            patch("worker.automation.WindowManager", return_value=self.window_manager),
            patch("worker.automation.WindowCapture", return_value=self.capture),
            patch("worker.automation.TemplateMatcher", return_value=Mock()),
            patch("worker.automation.InputController", return_value=self.inputs),
        ]
        for active_patch in self.patches:
            active_patch.start()
        self.addCleanup(self._cleanup_patches)
        self.runner = AutomationRunner(self.protocol, self.logger)

    def _cleanup_patches(self) -> None:
        for active_patch in reversed(self.patches):
            active_patch.stop()

    def test_bind_window_prewarms_and_start_reuses_cached_ocr(self) -> None:
        engine = Mock(device="gpu")
        thread = Mock()
        thread.is_alive.return_value = False

        with (
            patch("worker.automation.OcrEngine", return_value=engine) as ocr_cls,
            patch("worker.automation.threading.Thread", return_value=thread),
        ):
            self.runner.bind_current_window("星穹铁道", "gpu")
            self.runner.start(
                {
                    "config": {
                        "excludedCompetitors": [],
                        "excludedAffixes": [],
                        "targetEnvironments": [],
                        "ocrDevice": "gpu",
                        "windowTitleHint": "星穹铁道",
                        "matchThreshold": 80,
                    }
                }
            )

        ocr_cls.assert_called_once_with("gpu", self.logger)
        self.capture.grab.assert_called_once_with(self.bound_window)
        engine.warm_up.assert_called_once_with(self.capture.grab.return_value)
        thread.start.assert_called_once()

    def test_bind_window_recreates_cached_ocr_when_device_changes(self) -> None:
        gpu_engine = Mock(device="gpu")
        cpu_engine = Mock(device="cpu")

        with patch("worker.automation.OcrEngine", side_effect=[gpu_engine, cpu_engine]) as ocr_cls:
            self.runner.bind_current_window("星穹铁道", "gpu")
            self.runner.bind_current_window("星穹铁道", "cpu")

        self.assertEqual(ocr_cls.call_count, 2)
        gpu_engine.warm_up.assert_called_once_with(self.capture.grab.return_value)
        cpu_engine.warm_up.assert_called_once_with(self.capture.grab.return_value)

    def test_click_text_logs_fallback_coordinates_when_text_missing(self) -> None:
        self.runner.bound_window = self.bound_window
        self.inputs.click_matching_text.return_value = None

        result = self.runner._click_text(Mock(lines=[]), ["下一步"], fallback=(0.88, 0.89))

        self.assertEqual(result, "fallback")
        self.inputs.click_center.assert_called_once_with(self.bound_window, 0.88, 0.89)
        self.logger.warn.assert_called_once_with(
            "文本未命中，使用 fallback 坐标",
            labels=["下一步"],
            localX=2252,
            localY=1281,
            screenX=2252,
            screenY=1281,
        )


if __name__ == "__main__":
    unittest.main()
