import ctypes
import json
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, "src")
import webview

import avatar_ui as a

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

tmp = Path(tempfile.gettempdir()) / "ocwnl-interaction-onboarding.json"
tmp.write_text(json.dumps({"complete": True, "version": a.APP_VERSION}), encoding="utf-8")
a.ONBOARDING_FILE = tmp

api = a.AvatarControlApi()
root = a._resolve_ui_root()
assert root is not None
server, url = a._start_ui_server(root)
window = webview.create_window(
    a.WINDOW_TITLE,
    url=url,
    js_api=api,
    width=1280,
    height=840,
    min_size=(1040, 700),
    background_color="#08080a",
    text_select=True,
    frameless=True,
    easy_drag=False,
)
api._window = window
api._frameless = True

drag_calls: list[int] = []
_original_drag = api.window_start_drag


def _instrumented_drag():
    drag_calls.append(1)
    result = _original_drag()
    print("window_start_drag called ->", result, flush=True)
    return result


api.window_start_drag = _instrumented_drag

user32 = ctypes.windll.user32
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]


def rect_of(hwnd: int) -> wintypes.RECT:
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect


def drag(x1: int, y1: int, x2: int, y2: int, steps: int = 24) -> None:
    user32.SetCursorPos(x1, y1)
    time.sleep(0.15)
    user32.mouse_event(0x0002, 0, 0, 0, 0)  # left down
    time.sleep(0.2)
    for i in range(1, steps + 1):
        user32.SetCursorPos(
            int(x1 + (x2 - x1) * i / steps),
            int(y1 + (y2 - y1) * i / steps),
        )
        time.sleep(0.025)
    time.sleep(0.15)
    user32.mouse_event(0x0004, 0, 0, 0, 0)  # left up
    time.sleep(0.4)


def after_shown():
    time.sleep(1.0)
    hwnd = a._window_hwnd()
    a._enable_dark_titlebar()
    a._install_resize_borders(hwnd)


def verify():
    deadline = time.time() + 20
    while time.time() < deadline:
        if "CONTROL" in window.evaluate_js("document.body.innerText"):
            break
        time.sleep(0.4)
    try:
        hwnd = a._window_hwnd()
        user32.ShowWindow(hwnd, 9)
        fg = user32.GetForegroundWindow()
        fg_thread = user32.GetWindowThreadProcessId(fg, None)
        cur_thread = ctypes.windll.kernel32.GetCurrentThreadId()
        user32.AttachThreadInput(cur_thread, fg_thread, True)
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        user32.AttachThreadInput(cur_thread, fg_thread, False)
        time.sleep(0.8)
        print(
            "foreground:",
            user32.GetForegroundWindow(),
            "window:",
            hwnd,
            "focused:",
            window.evaluate_js("document.hasFocus()"),
        )
        start = rect_of(hwnd)
        print("start rect:", start.left, start.top, start.right - start.left, start.bottom - start.top)
        corner = ctypes.c_int(-1)
        ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.c_void_p(hwnd), ctypes.c_uint(33), ctypes.byref(corner), ctypes.sizeof(corner)
        )
        style = user32.GetWindowLongW(hwnd, -16)
        print("corner preference:", corner.value, "| WS_THICKFRAME:", bool(style & 0x00040000))
        window.evaluate_js(
            "window.__ev=[]; document.addEventListener('mousedown', function(e){"
            "window.__ev.push('down:'+e.target.tagName+':'+Math.round(e.clientX)+','+Math.round(e.clientY))"
            "}, true); document.addEventListener('mouseup', function(e){window.__ev.push('up')}, true);"
        )

        # WM_NCHITTEST probe: edges should report resize borders.
        width = start.right - start.left
        height = start.bottom - start.top
        probe = user32.SendMessageW(hwnd, 0x0084, 0, ((start.top + 2) << 16) | (start.left + 2))
        print("hit-test top-left:", probe)
        probe_bottom = user32.SendMessageW(
            hwnd, 0x0084, 0, ((start.bottom - 2) << 16) | (start.left + width // 2)
        )
        print("hit-test bottom edge:", probe_bottom)

        # Drag the custom titlebar (this exercises window_start_drag through JS).
        drag(start.left + width // 2, start.top + 26, start.left + width // 2 + 90, start.top + 26 + 55)
        moved = rect_of(hwnd)
        print("dom events:", window.evaluate_js("JSON.stringify(window.__ev || [])"))
        print("drag api calls:", len(drag_calls))
        print(
            "after drag rect:",
            moved.left,
            moved.top,
            moved.right - moved.left,
            moved.bottom - moved.top,
            "delta:",
            moved.left - start.left,
            moved.top - start.top,
        )

        # Resize from the right edge (this exercises the custom WndProc).
        before_resize = rect_of(hwnd)
        drag(
            before_resize.right - 3,
            (before_resize.top + before_resize.bottom) // 2,
            before_resize.right + 110,
            (before_resize.top + before_resize.bottom) // 2 + 40,
        )
        resized = rect_of(hwnd)
        print(
            "after resize rect:",
            resized.left,
            resized.top,
            resized.right - resized.left,
            resized.bottom - resized.top,
            "delta:",
            (resized.right - resized.left) - (before_resize.right - before_resize.left),
            (resized.bottom - resized.top) - (before_resize.bottom - before_resize.top),
        )

        api.window_toggle_maximize()
        time.sleep(0.8)
        maxed = rect_of(hwnd)
        monitor = user32.MonitorFromWindow(hwnd, 2)
        monitor_info = a._MONITORINFO()
        monitor_info.cbSize = ctypes.sizeof(a._MONITORINFO)
        user32.GetMonitorInfoW(monitor, ctypes.byref(monitor_info))
        print(
            "maximized rect:",
            maxed.left,
            maxed.top,
            maxed.right,
            maxed.bottom,
            "work area:",
            monitor_info.rcWork.left,
            monitor_info.rcWork.top,
            monitor_info.rcWork.right,
            monitor_info.rcWork.bottom,
        )
        api.window_toggle_maximize()
        time.sleep(0.6)
        restored = rect_of(hwnd)
        print(
            "restored rect:",
            restored.left,
            restored.top,
            restored.right - restored.left,
            restored.bottom - restored.top,
        )
    except Exception as exc:
        print("VERIFY ERROR:", type(exc).__name__, exc)
    finally:
        window.destroy()


window.events.shown += after_shown
try:
    webview.start(
        verify,
        gui="edgechromium",
        debug=False,
        private_mode=False,
        storage_path=str(a.DEST_DIR / "webview_cache_interaction"),
    )
finally:
    server.shutdown()
    server.server_close()
print("INTERACTION TEST DONE")
