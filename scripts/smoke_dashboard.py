import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "src")
import webview

import avatar_ui as a

# Keep the real first-run experience untouched while exercising the dashboard.
tmp = Path(tempfile.gettempdir()) / "ocwnl-smoke-onboarding.json"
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
    time.sleep(0.8)
    a._enable_dark_titlebar()
    a._install_resize_borders(a._window_hwnd())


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
    text = ""
    while time.time() < deadline:
        text = window.evaluate_js("document.body.innerText")
        if "CONTROL" in text and "Connecting to the desktop" not in text:
            break
        time.sleep(0.5)
    print("ready after splash:", "CONTROL" in text)
    try:
        for number, name in PAGES.items():
            window.evaluate_js(
                "window.dispatchEvent(new KeyboardEvent('keydown', "
                f"{{key: '{number}', ctrlKey: true, bubbles: true}}))"
            )
            time.sleep(0.55)
            text = window.evaluate_js(
                "document.querySelector('main') ? document.querySelector('main').innerText.replace(/\\n+/g, ' | ').slice(0, 240) : 'NO MAIN'"
            )
            print(f"page {name}: {text}")
            if "desktop bridge" in text.lower():
                print("  !! bridge error on", name)
        print("maximize:", api.window_toggle_maximize())
        time.sleep(0.5)
        print("maxed state:", api.get_window_state())
        print("restore:", api.window_toggle_maximize())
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
        storage_path=str(a.DEST_DIR / "webview_cache_smoke"),
    )
finally:
    server.shutdown()
    server.server_close()
print("DASHBOARD SMOKE DONE")
