"""Headless background daemon for VoidPT (CLI/TUI only).

The daemon keeps the ``AvatarControlApi`` auto-repair watcher alive without a
desktop window, tray icon, or web dashboard.  Manage it from the CLI/TUI:

    VoidPT background start
    VoidPT background status
    VoidPT background stop

It holds the single-instance mutex ``VoidPTBackground``, records its
PID/heartbeat in ``background.json`` and listens for a stop event so shutdown
is graceful.
"""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from ouc_common import CREATE_NO_WINDOW, DEST_DIR, SCRIPTS_DIR, append_log, ensure_dirs

BACKGROUND_LOG = DEST_DIR / "background.log"
BACKGROUND_STATE = DEST_DIR / "background.json"
MUTEX_NAME = "VoidPTBackground"
STOP_EVENT_NAME = f"Local\\{MUTEX_NAME}Stop"
MUTEX_ERROR_ALREADY_EXISTS = 183

_DETACHED_FLAGS = 0x00000008 | CREATE_NO_WINDOW  # DETACHED_PROCESS | CREATE_NO_WINDOW
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_EVENT_MODIFY_STATE = 0x0002
_WAIT_OBJECT_0 = 0
_STILL_ACTIVE = 259
_ERROR_ACCESS_DENIED = 5


def _log(message: str) -> None:
    try:
        ensure_dirs()
        append_log(BACKGROUND_LOG, message)
    except Exception:
        pass


def _kernel32():
    if sys.platform != "win32":
        return None
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.GetExitCodeProcess.restype = wintypes.BOOL
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateEventW.restype = wintypes.HANDLE
    k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k.OpenEventW.restype = wintypes.HANDLE
    k.SetEvent.argtypes = [wintypes.HANDLE]
    k.SetEvent.restype = wintypes.BOOL
    k.ResetEvent.argtypes = [wintypes.HANDLE]
    k.ResetEvent.restype = wintypes.BOOL
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    return k


def _pid_alive(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    if sys.platform != "win32":
        try:
            os.kill(int(pid), 0)
            return True
        except OSError:
            return False
    try:
        k = _kernel32()
        if k is None:
            return False
        handle = k.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return ctypes.get_last_error() == _ERROR_ACCESS_DENIED
        try:
            code = wintypes.DWORD()
            if not k.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == _STILL_ACTIVE
        finally:
            k.CloseHandle(handle)
    except Exception:
        return False


def _read_state() -> dict:
    try:
        data = json.loads(BACKGROUND_STATE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_state(data: dict) -> None:
    try:
        ensure_dirs()
        tmp = BACKGROUND_STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(BACKGROUND_STATE)
    except Exception:
        pass


def _remove_state() -> None:
    try:
        BACKGROUND_STATE.unlink(missing_ok=True)
    except Exception:
        pass


def background_status() -> dict:
    state = _read_state()
    try:
        pid = int(state.get("pid") or 0)
    except Exception:
        pid = 0
    if pid and _pid_alive(pid):
        started_at = int(state.get("started_at") or 0)
        heartbeat_at = int(state.get("heartbeat_at") or started_at or 0)
        return {
            "ok": True,
            "running": True,
            "mode": "cli",
            "pid": pid,
            "started_at": started_at,
            "heartbeat_at": heartbeat_at,
            "auto_repair": bool(state.get("auto_repair", True)),
            "repair_status": str(state.get("repair_status") or ""),
            "message": f"Background daemon is running (PID {pid}).",
        }
    if state:
        _remove_state()
    return {
        "ok": True,
        "running": False,
        "mode": "cli",
        "message": "Background daemon is not running.",
    }


def _find_pythonw() -> str | None:
    if not getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        pyw = exe.with_name("pythonw.exe")
        if pyw.is_file():
            return str(pyw)
        return str(exe) if exe.is_file() else None
    for cmd in ("pythonw.exe", "python.exe"):
        found = shutil.which(cmd)
        if found and "WindowsApps" not in found:
            return found
    return None


def _background_script() -> Path | None:
    here = Path(__file__).resolve().parent
    candidates: list[Path] = []
    if not getattr(sys, "frozen", False):
        candidates.append(here / "background_app.py")
    candidates.extend(
        [
            SCRIPTS_DIR / "background_app.py",
            Path.cwd() / "src" / "background_app.py",
            Path.cwd() / "background_app.py",
        ]
    )
    if not getattr(sys, "frozen", False):
        candidates.append(here.parent / "src" / "background_app.py")
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except Exception:
            continue
    return None


def _spawn_spec() -> tuple[list[str], Path]:
    """Return (command, cwd) for launching the daemon detached."""
    script = _background_script()
    pyw = _find_pythonw()
    if pyw and script is not None:
        return [pyw, str(script)], script.parent
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        if exe.name.lower() in ("opencodewithnolimit.exe", "voidpt-desktop.exe"):
            return [str(exe), "--background"], exe.parent
        return [str(exe), "background", "run"], exe.parent
    for exe in (
        SCRIPTS_DIR.parent / "bin" / "VoidPT.exe",
        DEST_DIR / "VoidPT.exe",
        Path(__file__).resolve().parent.parent / "VoidPT.exe",
    ):
        try:
            if exe.is_file():
                return [str(exe), "background", "run"], exe.parent
        except Exception:
            continue
    if script is not None:
        return [sys.executable, str(script)], script.parent
    return [sys.executable, "-m", "background_app"], Path.cwd()


def start_background_detached() -> tuple[bool, str]:
    cmd, cwd = _spawn_spec()
    try:
        kwargs: dict = {
            "cwd": str(cwd),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "close_fds": True,
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = _DETACHED_FLAGS
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0
            kwargs["startupinfo"] = startupinfo
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(cmd, **kwargs)
        return True, ""
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def ensure_background() -> dict:
    status = background_status()
    if status.get("running"):
        return status
    previous_pid = str(_read_state().get("pid") or "")
    ok, error = start_background_detached()
    if not ok:
        return {"ok": False, "running": False, "message": f"Could not start background daemon: {error}"}
    deadline = time.time() + 15.0
    while time.time() < deadline:
        time.sleep(0.35)
        status = background_status()
        if status.get("running") and str(status.get("pid")) != previous_pid:
            return {
                **status,
                "ok": True,
                "message": f"Background daemon started (PID {status.get('pid')}).",
            }
    status = background_status()
    if status.get("running"):
        return status
    return {
        "ok": False,
        "running": False,
        "message": f"Background daemon did not start. Check {BACKGROUND_LOG}.",
    }


def stop_background() -> dict:
    status = background_status()
    if not status.get("running"):
        _remove_state()
        return {"ok": True, "running": False, "message": "Background daemon is not running."}
    try:
        pid = int(status.get("pid") or 0)
    except Exception:
        pid = 0
    if not pid:
        return {"ok": False, "running": True, "message": "Background daemon PID is unknown."}

    signaled = False
    if sys.platform == "win32":
        try:
            k = _kernel32()
            if k is not None:
                event = k.OpenEventW(_EVENT_MODIFY_STATE, False, STOP_EVENT_NAME)
                if event:
                    try:
                        signaled = bool(k.SetEvent(event))
                    finally:
                        k.CloseHandle(event)
        except Exception:
            signaled = False
    else:
        try:
            os.kill(pid, signal.SIGTERM)
            signaled = True
        except Exception:
            signaled = False

    if signaled:
        deadline = time.time() + 8.0
        while time.time() < deadline:
            if not _pid_alive(pid):
                break
            time.sleep(0.25)

    if _pid_alive(pid):
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                timeout=8.0,
            )
        except Exception:
            pass
        deadline = time.time() + 3.0
        while time.time() < deadline and _pid_alive(pid):
            time.sleep(0.2)

    _remove_state()
    if _pid_alive(pid):
        return {
            "ok": False,
            "running": True,
            "pid": pid,
            "message": f"Background daemon (PID {pid}) did not stop.",
        }
    return {"ok": True, "running": False, "message": f"Stopped background daemon (PID {pid})."}


def run_background() -> int:
    ensure_dirs()
    k = _kernel32()
    mutex = None
    event = None
    if k is not None:
        mutex = k.CreateMutexW(None, False, f"Local\\{MUTEX_NAME}")
        err = ctypes.get_last_error()
        if not mutex:
            _log(f"background daemon start failed: CreateMutexW error {err}")
            return 1
        if err == MUTEX_ERROR_ALREADY_EXISTS:
            k.CloseHandle(mutex)
            return 0
        event = k.CreateEventW(None, True, False, STOP_EVENT_NAME)
        if event:
            k.ResetEvent(event)

    stop_flag = {"stop": False}

    def _handle_signal(_signum, _frame) -> None:
        stop_flag["stop"] = True

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _handle_signal)
            except Exception:
                pass

    api = None
    try:
        import avatar_ui

        api = avatar_ui.AvatarControlApi()
        api._background_mode = True
        api._dashboard_url = ""
        started_at = int(time.time())
        state = {
            "pid": os.getpid(),
            "mode": "cli",
            "started_at": started_at,
            "heartbeat_at": started_at,
            "auto_repair": bool(getattr(api, "_repair_enabled", True)),
            "repair_status": str(getattr(api, "_repair_status", "") or ""),
        }
        _write_state(state)
        _log(f"background daemon started pid={os.getpid()} mode=cli")

        try:
            interval = float(os.environ.get("OUC_BACKGROUND_HEARTBEAT", "10"))
        except Exception:
            interval = 10.0
        interval = max(2.0, min(interval, 60.0))
        next_beat = time.time() + interval

        while not stop_flag["stop"]:
            if k is not None and event:
                rc = k.WaitForSingleObject(event, 1000)
                if rc == _WAIT_OBJECT_0:
                    break
            else:
                time.sleep(1.0)
            now = time.time()
            if now >= next_beat:
                state["heartbeat_at"] = int(now)
                state["auto_repair"] = bool(getattr(api, "_repair_enabled", True))
                state["repair_status"] = str(getattr(api, "_repair_status", "") or "")
                _write_state(state)
                next_beat = now + interval

        _log("background daemon stopped")
        return 0
    except Exception as exc:
        _log(f"background daemon crashed: {type(exc).__name__}: {exc}")
        return 1
    finally:
        _remove_state()
        if event and k is not None:
            try:
                k.CloseHandle(event)
            except Exception:
                pass
        if mutex and k is not None:
            try:
                k.CloseHandle(mutex)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(run_background())
