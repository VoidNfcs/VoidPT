import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "src")
import webview

import avatar_ui as a

tmp = Path(tempfile.gettempdir()) / "ocwnl-buttons-onboarding.json"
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


def after_shown():
    time.sleep(1.0)
    a._enable_dark_titlebar()
    a._install_resize_borders(a._window_hwnd())


def verify():
    deadline = time.time() + 20
    while time.time() < deadline:
        if "CONTROL" in window.evaluate_js("document.body.innerText"):
            break
        time.sleep(0.4)
    try:
        time.sleep(0.5)
        print("minimize click:", window.evaluate_js("document.querySelector('[aria-label=\"Minimize\"]').click(); true"))
        time.sleep(0.7)
        try:
            print("native state:", window.native.WindowState)
        except Exception as exc:
            print("native state error:", exc)
        window.restore()
        time.sleep(0.7)
        print("restored state:", window.native.WindowState)
        print("close click:", window.evaluate_js("document.querySelector('[aria-label=\"Close\"]').click(); true"))
        time.sleep(0.8)
    except Exception as exc:
        print("VERIFY ERROR:", type(exc).__name__, exc)
    finally:
        try:
            window.destroy()
        except Exception:
            pass


window.events.shown += after_shown
try:
    webview.start(
        verify,
        gui="edgechromium",
        debug=False,
        private_mode=False,
        storage_path=str(a.DEST_DIR / "webview_cache_buttons"),
    )
    print("webview loop returned")
finally:
    server.shutdown()
    server.server_close()
print("BUTTON TEST DONE")
