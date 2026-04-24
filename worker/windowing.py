from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .models import BoundWindowInfo, WindowRect

try:  # pragma: no cover - Windows only
    import win32con
    import win32gui
except Exception as error:  # pragma: no cover - handled at runtime
    win32con = None
    win32gui = None
    _WINDOW_IMPORT_ERROR = error
else:
    _WINDOW_IMPORT_ERROR = None


def _require_windows() -> None:
    if win32gui is None or win32con is None:
        raise RuntimeError("pywin32 未安装或当前平台不支持") from _WINDOW_IMPORT_ERROR


class WindowManager:
    def __init__(self) -> None:
        _require_windows()

    def _enum_windows(self) -> list[BoundWindowInfo]:
        windows: list[BoundWindowInfo] = []

        def callback(hwnd: int, _extra: int) -> None:
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd)
            if not title.strip():
                return
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            rect = WindowRect(x=left, y=top, width=right - left, height=bottom - top)
            windows.append(BoundWindowInfo(handle=hwnd, title=title, rect=rect))

        win32gui.EnumWindows(callback, 0)
        return windows

    def get_foreground_window(self) -> BoundWindowInfo:
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd)
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        return BoundWindowInfo(
            handle=hwnd,
            title=title,
            rect=WindowRect(x=left, y=top, width=right - left, height=bottom - top),
        )

    def bind_window(self, title_hint: str = "") -> BoundWindowInfo:
        if title_hint.strip():
            lowered = title_hint.strip().lower()
            for window in self._enum_windows():
                if lowered in window.title.lower():
                    return window
        return self.get_foreground_window()

    def refresh_window(self, bound: BoundWindowInfo) -> BoundWindowInfo:
        if bound.handle is None:
            raise RuntimeError("尚未绑定窗口")
        left, top, right, bottom = win32gui.GetWindowRect(bound.handle)
        return BoundWindowInfo(
            handle=bound.handle,
            title=win32gui.GetWindowText(bound.handle),
            rect=WindowRect(x=left, y=top, width=right - left, height=bottom - top),
        )

    def activate(self, bound: BoundWindowInfo) -> BoundWindowInfo:
        if bound.handle is None:
            raise RuntimeError("尚未绑定窗口")
        
        try:
            win32gui.ShowWindow(bound.handle, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(bound.handle)
        except Exception:
            # 模拟按下 Alt 键绕过 Windows 拒绝后台程序抢夺焦点的限制 (error 5)
            import ctypes
            ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)
            try:
                win32gui.SetForegroundWindow(bound.handle)
            except Exception:
                pass
            ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
            
        return self.refresh_window(bound)

