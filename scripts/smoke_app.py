import sys
import time

sys.path.insert(0, "src")
import webview

import avatar_ui as a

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


def verify():
    time.sleep(5)
    try:
        print(
            "ui text:",
            window.evaluate_js("document.body.innerText.replace(/\\n+/g, ' | ').slice(0, 500)"),
        )
        print(
            "error visible:",
            window.evaluate_js(
                "document.body.innerText.indexOf('desktop bridge') !== -1"
            ),
        )
        print(
            "api keys:",
            window.evaluate_js("Object.keys(window.pywebview.api).sort().join(',')"),
        )
        print(
            "get_state type:",
            window.evaluate_js("typeof window.pywebview.api.get_state"),
        )
        print(
            "fixed_api:",
            window.evaluate_js("typeof window.pywebview.api.fix_issue"),
        )
        print(
            "bridge call test:",
            window.evaluate_js(
                "window.pywebview.api.get_app_meta().then(function(v){return JSON.stringify(v)})"
            ),
        )
        print("hwnd:", a._window_hwnd(), "native:", hex(int(window.native.Handle.ToInt64())))
        print("window state:", api.get_window_state())
        print("resize test:", api.window_resize(1100, 760))
        print("maximize test:", api.window_toggle_maximize())
        time.sleep(0.4)
        print("after maximize:", api.get_window_state())
        print("restore test:", api.window_toggle_maximize())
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
print("SMOKE DONE")
