import ctypes
import json
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, "src")
import webview
from PIL import Image

import avatar_ui as a

OUT = Path(tempfile.gettempdir()) / "opencode" / "ocwnl-captures"
OUT.mkdir(parents=True, exist_ok=True)

tmp = Path(tempfile.gettempdir()) / "ocwnl-capture-onboarding.json"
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


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def capture(hwnd: int, name: str) -> None:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    memdc = gdi32.CreateCompatibleDC(hdc)
    bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
    gdi32.SelectObject(memdc, bitmap)
    user32.PrintWindow(hwnd, memdc, 2)
    header = BITMAPINFOHEADER()
    header.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    header.biWidth = width
    header.biHeight = -height
    header.biPlanes = 1
    header.biBitCount = 32
    header.biCompression = 0
    buffer = ctypes.create_string_buffer(width * height * 4)
    gdi32.GetDIBits(memdc, bitmap, 0, height, buffer, ctypes.byref(header), 0)
    image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1)
    image.save(OUT / name)
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memdc)
    user32.ReleaseDC(hwnd, hdc)
    print("captured", OUT / name)


def after_shown():
    time.sleep(1.0)
    hwnd = a._window_hwnd()
    a._enable_dark_titlebar()
    a._install_resize_borders(hwnd)


PAGES = {
    1: "overview",
    2: "routing",
    3: "protection",
    4: "diagnostics",
    5: "logs",
    6: "setup",
    7: "about",
}


def verify():
    deadline = time.time() + 20
    while time.time() < deadline:
        text = window.evaluate_js("document.body.innerText")
        if "CONTROL" in text:
            break
        time.sleep(0.4)
    try:
        for number, name in PAGES.items():
            window.evaluate_js(
                "window.dispatchEvent(new KeyboardEvent('keydown', "
                f"{{key: '{number}', ctrlKey: true, bubbles: true}}))"
            )
            time.sleep(0.8)
            capture(a._window_hwnd(), f"{number}-{name}.png")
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
        storage_path=str(a.DEST_DIR / "webview_cache_capture"),
    )
finally:
    server.shutdown()
    server.server_close()
print("CAPTURE PAGES DONE")
