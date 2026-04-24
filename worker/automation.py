from __future__ import annotations

import threading
import time
from typing import Any

from .actions import InputController
from .capture import WindowCapture
from .logger import ProtocolLogger
from .models import AppConfig, BoundWindowInfo, RuntimeSnapshot
from .ocr_engine import OcrEngine
from .protocol import JsonLineProtocol
from .resources import load_catalog
from .states import ScreenState, classify_stage, parse_rivals
from .templates import TemplateMatcher
from .windowing import WindowManager


class AutomationRunner:
    def __init__(self, protocol: JsonLineProtocol, logger: ProtocolLogger) -> None:
        self.protocol = protocol
        self.logger = logger
        self.catalog = load_catalog()
        self.window_manager = WindowManager()
        self.capture = WindowCapture()
        self.templates = TemplateMatcher()
        self.inputs = InputController()
        self.config = AppConfig([], [], [])
        self.snapshot = RuntimeSnapshot()
        self.bound_window: BoundWindowInfo | None = None
        self.ocr_engine: OcrEngine | None = None
        self._ocr_device_preference: str | None = None
        self._ocr_warmed_up = False
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def bind_current_window(self, title_hint: str = "", ocr_device: str = "auto") -> BoundWindowInfo:
        with self._lock:
            self.bound_window = self.window_manager.bind_window(title_hint)
            self.snapshot.bound_window = self.bound_window
            self.protocol.send_event("boundWindow", self.bound_window.to_payload())
            self._ensure_ocr_engine(ocr_device)
            self._prewarm_ocr()
            self._emit_status()
            return self.bound_window

    def start(self, payload: dict[str, Any]) -> None:
        if self._thread and self._thread.is_alive():
            raise RuntimeError("刷取任务已在运行中")
        self.config = AppConfig.from_payload(payload["config"])
        self._ensure_ocr_engine(self.config.ocr_device)
        self._prewarm_ocr()
        self._stop_event.clear()
        self._pause_event.set()
        self._thread = threading.Thread(target=self._run_loop, name="hbzz-runner", daemon=True)
        self._thread.start()

    def pause(self) -> None:
        self._pause_event.clear()
        self.snapshot.phase = "paused"
        self._emit_phase("paused")
        self._emit_status()

    def resume(self) -> None:
        self._pause_event.set()
        self._emit_phase("navigating")

    def stop(self) -> None:
        self._stop_event.set()
        self._pause_event.set()
        self.snapshot.phase = "idle"
        self.snapshot.last_decision = "已停止"
        self._emit_phase("idle")
        self._emit_status()

    def ping(self) -> None:
        self.logger.info("worker ping")

    def _emit_phase(self, phase: str) -> None:
        self.snapshot.phase = phase
        self.protocol.send_event("phase", phase)

    def _emit_status(self) -> None:
        self.protocol.send_event("status", self.snapshot.to_payload())

    def _emit_decision(self, message: str) -> None:
        self.snapshot.last_decision = message
        self.protocol.send_event("matchDecision", {"message": message})
        self._emit_status()

    def _check_control_flags(self) -> None:
        if self._stop_event.is_set():
            raise RuntimeError("stop_requested")
        while not self._pause_event.is_set():
            if self._stop_event.is_set():
                raise RuntimeError("stop_requested")
            time.sleep(0.2)

    def _ensure_ocr_engine(self, device_preference: str) -> OcrEngine:
        normalized = device_preference if device_preference in {"auto", "gpu", "cpu"} else "auto"
        if self.ocr_engine is not None and self._ocr_device_preference == normalized:
            self.logger.info(
                "复用已缓存 PaddleOCR",
                requestedDevice=normalized,
                device=self.ocr_engine.device,
            )
            return self.ocr_engine
        self.logger.info("初始化 PaddleOCR", requestedDevice=normalized)
        self.ocr_engine = OcrEngine(normalized, self.logger)
        self._ocr_device_preference = normalized
        self._ocr_warmed_up = False
        return self.ocr_engine

    def _prewarm_ocr(self) -> None:
        if self.ocr_engine is None or self._ocr_warmed_up:
            return
        image = None
        if self.bound_window is not None:
            try:
                image = self.capture.grab(self.bound_window)
            except Exception as error:
                self.logger.warn("窗口截图预热失败，改用空白帧预热 OCR", error=str(error))
        start = time.perf_counter()
        self.ocr_engine.warm_up(image)
        self._ocr_warmed_up = True
        self.logger.info(
            "PaddleOCR 预热完成",
            device=self.ocr_engine.device,
            elapsedMs=int((time.perf_counter() - start) * 1000),
        )

    def _capture_state(self) -> ScreenState:
        self._check_control_flags()
        if self.bound_window is None:
            self.bound_window = self.window_manager.bind_window(self.config.window_title_hint)
            self.protocol.send_event("boundWindow", self.bound_window.to_payload())
        self.bound_window = self.window_manager.activate(self.bound_window)
        image = self.capture.grab(self.bound_window)
        if self.ocr_engine is None:
            raise RuntimeError("OCR 引擎尚未初始化")
        lines = self.ocr_engine.read(image)
        return ScreenState(stage=classify_stage(lines), lines=lines)

    def _wait_for_stage(self, expected: set[str], timeout: float = 20.0) -> ScreenState:
        start = time.time()
        last_state = ScreenState(stage="unknown", lines=[])
        while time.time() - start < timeout:
            state = self._capture_state()
            last_state = state
            if state.stage in expected:
                return state
            if state.stage == "tutorial":
                self._emit_decision("检测到过场提示，点击空白继续")
                self.inputs.click_center(self.bound_window, 0.5, 0.5)
            time.sleep(0.6)
        raise RuntimeError(f"等待阶段超时，期望 {expected}，实际 {last_state.stage}")

    def _click_text(self, state: ScreenState, labels: list[str], fallback: tuple[float, float] | None = None) -> str:
        if self.bound_window is None:
            raise RuntimeError("尚未绑定窗口")
        match = self.inputs.click_matching_text(
            self.bound_window,
            state.lines,
            labels,
            self.config.match_threshold,
            fallback_hint=fallback,
        )
        if match is not None:
            if match.line is not None and self.bound_window.rect is not None:
                cx, cy = match.line.center
                ax = self.bound_window.rect.x + cx
                ay = self.bound_window.rect.y + cy
                self.logger.info(f"执行点击: [{match.canonical}] (局部: {cx},{cy} | 屏幕: {ax},{ay})")
            return match.canonical
        if fallback is None:
            raise RuntimeError(f"未找到文本按钮: {labels}")
        if self.bound_window.rect is not None:
            rect = self.bound_window.rect
            fx = int(rect.width * fallback[0])
            fy = int(rect.height * fallback[1])
            ax = rect.x + fx
            ay = rect.y + fy
            self.logger.warn(
                "文本未命中，使用 fallback 坐标",
                labels=labels,
                localX=fx,
                localY=fy,
                screenX=ax,
                screenY=ay,
            )
        else:
            self.logger.warn("文本未命中，使用 fallback 坐标", labels=labels, fallback=fallback)
        self.inputs.click_center(self.bound_window, fallback[0], fallback[1])
        return "fallback"

    def _click_template_back(self) -> None:
        if self.bound_window is None:
            raise RuntimeError("尚未绑定窗口")
        image = self.capture.grab(self.bound_window)
        matched = self.templates.match(image, "battleBackButton")
        if matched is not None:
            self.inputs.click_point(self.bound_window.rect.x + matched.x, self.bound_window.rect.y + matched.y)
            return
        self.inputs.click_center(self.bound_window, 0.04, 0.065)

    def _navigate_to_rivals(self) -> ScreenState:
        for _ in range(12):
            state = self._capture_state()
            if state.stage == "home":
                self._emit_phase("navigating")
                self._emit_decision("从活动首页进入货币战争")
                self._click_text(state, ["开始货币战争", "开始「货币战争」", "货币战争"], fallback=(0.86, 0.89))
                continue
            if state.stage == "mode-select":
                self._emit_decision("进入标准博弈")
                self._click_text(state, ["进入标准博弈"], fallback=(0.88, 0.89))
                continue
            if state.stage == "difficulty":
                self._emit_decision("确认难度并开始对局")
                self._click_text(state, ["开始对局"], fallback=(0.88, 0.89))
                continue
            if state.stage == "tutorial":
                self._emit_decision("跳过位面提示")
                self.inputs.click_center(self.bound_window, 0.5, 0.5)
                continue
            if state.stage == "rivals":
                return state
            if state.stage in {"battle", "abort-prompt", "battle-failed", "settlement-summary", "settlement-final"}:
                self._emit_decision("检测到残局，先回到活动首页")
                self._reset_to_home(state)
                continue
            time.sleep(0.5)
        raise RuntimeError("无法导航到竞争对手页面")

    def _read_rivals(self, state: ScreenState) -> tuple[bool, ScreenState]:
        self._emit_phase("reading-rivals")
        recognized = parse_rivals(state.lines, self.catalog, self.config.match_threshold)
        self.protocol.send_event("recognizedData", recognized.to_payload())
        excluded_competitors = [
            name for name in recognized.competitors if name in self.config.excluded_competitors
        ]
        excluded_affixes = [
            name for name in recognized.affixes if name in self.config.excluded_affixes
        ]
        reject = bool(excluded_competitors or excluded_affixes)
        if reject:
            reasons = excluded_competitors + excluded_affixes
            self._emit_decision(f"本局必弃：命中排除项 {' / '.join(reasons)}")
        else:
            self._emit_decision("竞争对手与词缀通过筛选，继续读取投资环境")
        self._click_text(state, ["下一步"], fallback=(0.88, 0.89))
        next_state = self._wait_for_stage({"tutorial", "environments"})
        if next_state.stage == "tutorial":
            self.inputs.click_center(self.bound_window, 0.5, 0.5)
            next_state = self._wait_for_stage({"environments"})
        return reject, next_state

    def _extract_environment_options(self, state: ScreenState) -> list[str]:
        current_state = state
        for attempt in range(8):
            recognized = parse_rivals(current_state.lines, self.catalog, self.config.match_threshold)
            self.protocol.send_event("recognizedData", recognized.to_payload())
            if recognized.environments:
                if attempt > 0:
                    self._emit_decision(f"投资环境首轮为空，重试后命中 {len(recognized.environments)} 个候选项")
                return recognized.environments
            if attempt == 0:
                self._emit_decision("投资环境首轮为空，等待页面稳定后重试")
            time.sleep(0.4)
            current_state = self._capture_state()
        raise RuntimeError("投资环境识别连续为空")

    def _click_environment(self, state: ScreenState, target_name: str | None) -> None:
        if self.bound_window is None:
            raise RuntimeError("尚未绑定窗口")
        if target_name:
            match = self.inputs.click_matching_text(
                self.bound_window,
                state.lines,
                [target_name],
                self.config.match_threshold,
            )
            if match is not None:
                return
        environment_matches = parse_rivals(state.lines, self.catalog, self.config.match_threshold).environments
        if environment_matches:
            target = self.inputs.click_matching_text(
                self.bound_window,
                state.lines,
                [environment_matches[0]],
                self.config.match_threshold,
            )
            if target is not None:
                return
        self.inputs.click_center(self.bound_window, 0.23, 0.44)

    def _handle_environments(self, state: ScreenState, reject: bool) -> None:
        self._emit_phase("reading-environments")
        self.snapshot.refreshed = False
        self._emit_status()
        environments = self._extract_environment_options(state)
        matched_target = next(
            (name for name in environments if name in self.config.target_environments),
            None,
        )

        if matched_target is None:
            self._emit_phase("refreshing-environments")
            self._emit_decision("首轮未命中目标投资环境，执行一次刷新")
            self.inputs.click_center(self.bound_window, 0.355, 0.92)
            self.snapshot.refreshed = True
            self._emit_status()
            time.sleep(0.9)
            state = self._wait_for_stage({"environments"})
            environments = self._extract_environment_options(state)
            matched_target = next(
                (name for name in environments if name in self.config.target_environments),
                None,
            )

        keep_run = matched_target is not None and not reject
        if keep_run:
            self._emit_decision(f"命中目标投资环境：{matched_target}")
            self._click_environment(state, matched_target)
        else:
            self._emit_decision("未命中目标投资环境或本局已判定弃局，选择最左侧投资环境入局")
            self._click_environment(state, None)

        refreshed_state = self._wait_for_stage({"environments"})
        self._emit_phase("confirming-entry")
        self._click_text(refreshed_state, ["确认"], fallback=(0.60, 0.92))
        battle_state = self._wait_for_stage({"battle"})

        if keep_run:
            self.snapshot.successes += 1
            self._emit_phase("completed")
            self.protocol.send_event(
                "success",
                {
                    "message": f"命中 {matched_target}，已停在 1-1 备战界面",
                    "stage": battle_state.stage,
                },
            )
            self._emit_status()
            self._stop_event.set()
            return

        self._emit_phase("aborting-run")
        self._abort_from_battle(battle_state)
        self.snapshot.refreshed = False
        self._emit_status()

    def _abort_from_battle(self, state: ScreenState) -> None:
        for _ in range(15):
            current = self._capture_state()
            if current.stage == "battle":
                self._emit_decision("进入 1-1，执行放弃链路")
                self._click_template_back()
                continue
            if current.stage == "abort-prompt":
                self._click_text(current, ["放弃并结算"], fallback=(0.40, 0.69))
                continue
            if current.stage == "battle-failed":
                self._click_text(current, ["下一步"], fallback=(0.50, 0.80))
                continue
            if current.stage == "settlement-summary":
                self._click_text(current, ["下一页"], fallback=(0.50, 0.88))
                continue
            if current.stage == "settlement-final":
                self._click_text(current, ["返回货币战争"], fallback=(0.50, 0.88))
                continue
            if current.stage == "home":
                self._emit_decision("已返回货币战争活动首页，准备下一轮")
                return
            time.sleep(0.5)
        raise RuntimeError("放弃链路未能回到首页")

    def _reset_to_home(self, state: ScreenState) -> None:
        if state.stage == "battle":
            self._abort_from_battle(state)
            return
        if state.stage == "abort-prompt":
            self._click_text(state, ["放弃并结算"], fallback=(0.40, 0.69))
            self._abort_from_battle(self._wait_for_stage({"battle-failed"}))
            return
        if state.stage == "battle-failed":
            self._abort_from_battle(state)
            return
        if state.stage in {"settlement-summary", "settlement-final"}:
            self._abort_from_battle(state)

    def _run_once(self) -> None:
        self.snapshot.cycles += 1
        self.snapshot.refreshed = False
        self._emit_status()
        rivals_state = self._navigate_to_rivals()
        reject, env_state = self._read_rivals(rivals_state)
        self._handle_environments(env_state, reject)

    def _run_loop(self) -> None:
        self._emit_phase("binding")
        try:
            self.bind_current_window(self.config.window_title_hint)
            while not self._stop_event.is_set():
                try:
                    self._run_once()
                except RuntimeError as error:
                    if str(error) == "stop_requested":
                        break
                    self.logger.exception("自动流程出错", error)
                    self.protocol.send_event("error", {"message": str(error)})
                    self.snapshot.phase = "error"
                    self._emit_status()
                    time.sleep(1.0)
                time.sleep(0.6)
        finally:
            if not self._stop_event.is_set():
                self.snapshot.phase = "idle"
                self._emit_status()
