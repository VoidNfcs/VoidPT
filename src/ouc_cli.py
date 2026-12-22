#!/usr/bin/env python3
"""VoidPT — terminal control center (CLI + interactive TUI).

A dependency-free companion to the desktop app: every control that exists in
the window is available from a terminal, either through a full-screen
dashboard (``VoidPT`` / ``VoidPT tui``) or through
scriptable subcommands (``VoidPT status --json``,
``VoidPT hop``, ...).

The CLI reuses the same backend controller as the desktop shell
(``avatar_ui.AvatarControlApi``); it does not need pywebview or psutil.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shutil
import signal
import sys
import threading
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

APP_NAME = "VoidPT"
APP_VERSION = "4.0.0"
BRAND = "VoidPT"

# ---------------------------------------------------------------------------
# ANSI helpers
# ---------------------------------------------------------------------------

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_STYLE_CODES = {
    "bold": "1",
    "dim": "2",
    "italic": "3",
    "underline": "4",
    "reverse": "7",
    "black": "30",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "gray": "90",
    "brightred": "91",
    "brightgreen": "92",
    "brightyellow": "93",
    "brightblue": "94",
    "brightmagenta": "95",
    "brightcyan": "96",
    "brightwhite": "97",
    "orange": "38;5;215",
    "mint": "38;5;48",
    "sky": "38;5;117",
    "pink": "38;5;218",
    "muted": "38;5;250",
    "faint": "38;5;240",
    "bg-red": "41",
    "bg-green": "42",
    "bg-yellow": "43",
    "bg-blue": "44",
    "bg-magenta": "45",
    "bg-cyan": "46",
    "bg-gray": "100",
    "bg-sel": "48;5;236",
    "bg-tab": "48;5;24",
    "bg-panel": "48;5;235",
}
_COLOR = True

TONE_COLOR = {
    "ok": "brightgreen",
    "warn": "yellow",
    "bad": "brightred",
    "busy": "cyan",
    "info": "cyan",
}

PAGE_ORDER = ["overview", "routing", "protection", "diagnostics", "logs", "setup"]
PAGE_LABELS = {
    "overview": "Overview",
    "routing": "Routing",
    "protection": "Protection",
    "diagnostics": "Diagnostics",
    "logs": "Logs",
    "setup": "Setup",
}
LOG_SOURCES = ["guard", "keeper", "opencode", "proxy"]


def _sgr(style_str: str) -> str:
    if not _COLOR or not style_str:
        return ""
    codes: list[str] = []
    for token in style_str.replace(",", " ").split():
        code = _STYLE_CODES.get(token.lower())
        if code and code not in codes:
            codes.append(code)
    return f"\x1b[{';'.join(codes)}m" if codes else ""


def paint(text: object, style_str: str = "") -> str:
    text = str(text)
    if not _COLOR or not style_str:
        return text
    prefix = _sgr(style_str)
    return f"{prefix}{text}\x1b[0m" if prefix else text


def _strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", str(text))


def vlen(text: str) -> int:
    return len(_strip_ansi(str(text)))


def truncate(text: str, width: int) -> str:
    """Cut an ANSI-styled string to ``width`` visible columns, adding an ellipsis."""
    text = str(text)
    if width <= 0:
        return ""
    if vlen(text) <= width:
        return text
    limit = max(1, width - 1)
    out: list[str] = []
    vis = 0
    i = 0
    saw_ansi = False
    n = len(text)
    while i < n and vis < limit:
        ch = text[i]
        if ch == "\x1b":
            m = _ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                saw_ansi = True
                i = m.end()
                continue
        out.append(ch)
        vis += 1
        i += 1
    out.append("…")
    res = "".join(out)
    if saw_ansi:
        res += "\x1b[0m"
    return res


def pad(text: str, width: int, align: str = "left") -> str:
    text = str(text)
    if width <= 0:
        return ""
    if vlen(text) > width:
        text = truncate(text, width)
    gap = max(0, width - vlen(text))
    if align == "right":
        return " " * gap + text
    if align == "center":
        left = gap // 2
        return " " * left + text + " " * (gap - left)
    return text + " " * gap


def wrap_text(text: str, width: int) -> list[str]:
    """Wrap plain text to ``width`` columns on word boundaries."""
    text = re.sub(r"\s+", " ", str(text)).strip()
    if not text:
        return []
    if width <= 8:
        width = 8
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for word in words:
        while len(word) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:width])
            word = word[width:]
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= width:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _enable_windows_vt() -> bool:
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_ulong()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        if mode.value & 0x0004:  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
    except Exception:
        return False


def configure_color(force_off: bool = False, stream: object | None = None) -> bool:
    """Decide whether ANSI colours should be emitted and configure the console."""
    global _COLOR
    stream = stream if stream is not None else sys.stdout
    if force_off or os.environ.get("NO_COLOR") is not None:
        _COLOR = False
        return False
    if os.environ.get("TERM", "").lower() == "dumb":
        _COLOR = False
        return False
    isatty = False
    try:
        isatty = bool(stream is not None and stream.isatty())
    except Exception:
        isatty = False
    if not isatty:
        _COLOR = False
        return False
    _COLOR = _enable_windows_vt()
    return _COLOR


def _ensure_stdio() -> bool:
    """Make sure stdin/stdout/stderr exist (windowed .exe builds start without them)."""
    if sys.stdout is not None and sys.stderr is not None and sys.stdin is not None:
        return True
    try:
        if sys.platform == "win32":
            import ctypes

            ctypes.windll.kernel32.AttachConsole(-1)
        if sys.stdin is None:
            sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
        if sys.stdout is None:
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        if sys.stderr is None:
            sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Small formatters shared by the report and the TUI
# ---------------------------------------------------------------------------


def fmt_age(seconds: object) -> str:
    if seconds is None:
        return "never"
    try:
        s = int(max(0.0, float(seconds)))
    except Exception:
        return "never"
    if s < 5:
        return "just now"
    if s < 60:
        return f"{s}s ago"
    m = s // 60
    if m < 60:
        return f"{m}m ago"
    h = m // 60
    if h < 24:
        return f"{h}h {m % 60}m ago" if m % 60 else f"{h}h ago"
    return f"{h // 24}d ago"


def fmt_ts(ts: object) -> str:
    try:
        t = int(ts or 0)
    except Exception:
        return "never"
    if t <= 0:
        return "never"
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def fmt_clock(ts: object) -> str:
    try:
        t = int(ts or 0)
    except Exception:
        return "--:--"
    if t <= 0:
        return "--:--"
    return time.strftime("%H:%M", time.localtime(t))


def fmt_bytes(n: object) -> str:
    try:
        size = float(n or 0)
    except Exception:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"


def tone_of(health: dict) -> str:
    status = str((health or {}).get("status", "warn"))
    return status if status in TONE_COLOR else "warn"


def mode_label(egress: dict) -> str:
    egress = egress or {}
    mode = str(egress.get("mode", "warp") or "warp")
    names = {
        "warp": "Cloudflare WARP",
        "clean": "Clean Endpoint",
        "tor": "Tor Network",
        "custom": "Custom Proxy Pool",
    }
    text = names.get(mode, mode.upper())
    if mode in ("warp", "clean"):
        scope = str(egress.get("warp_scope", "") or "")
        if scope == "tun":
            text += " · Full System TUN"
        elif scope == "isolated":
            text += " · App-Only (isolated)"
    return text


def warp_phrase(warp: dict) -> str:
    warp = warp or {}
    if not warp.get("installed"):
        return paint("not installed", "brightred")
    if warp.get("rotating"):
        return paint("● rotating…", "cyan")
    if warp.get("connected"):
        return paint("● " + str(warp.get("status_text") or "Connected"), "green") + paint(
            f" · {warp.get('mode') or 'unknown'}", "muted"
        )
    return paint("○ " + str(warp.get("status_text") or "Disconnected"), "yellow")


def heartbeat_phrase(age: object) -> str:
    if age is None:
        return paint("heartbeat never", "muted")
    try:
        fresh = float(age) <= 240.0
    except Exception:
        fresh = False
    text = f"heartbeat {fmt_age(age)}"
    return paint(text, "green" if fresh else "yellow")


def probe_phrase(probe: dict) -> str:
    probe = probe or {}
    code = str(probe.get("code") or "unknown")
    ms = probe.get("ms") or 0
    if code == "ok":
        return paint("● ok", "green") + (paint(f" · {ms} ms", "muted") if ms else "")
    if code == "unknown" and (probe.get("checking") or probe.get("ok") is None):
        return paint("◌ checking…", "cyan")
    labels = {
        "proxy_down": "proxy down",
        "timeout": "timeout",
        "upstream": "upstream failure",
        "offline": "offline",
        "unknown": "not checked yet",
    }
    tone = "yellow" if code in ("proxy_down", "unknown") else "brightred"
    text = labels.get(code, code)
    return paint("● " + text, tone) + (paint(f" · {ms} ms", "muted") if ms else "")


def issue_lines(issue: dict, width: int, detail: bool = True) -> list[str]:
    """Format one health issue as one or more indented lines."""
    level = issue.get("level", "warn")
    tone = "brightred" if level == "bad" else "yellow"
    icon = "✗" if level == "bad" else "!"
    lines: list[str] = []
    head = f"{icon} {issue.get('title') or 'Issue'}"
    fix = issue.get("fix")
    if fix:
        head += f"  [{issue.get('fix_label') or fix}]"
    lines.append("    " + paint(head, f"bold {tone}"))
    if detail and issue.get("detail"):
        for part in wrap_text(str(issue.get("detail")), max(20, width - 8)):
            lines.append("      " + paint(part, "muted"))
    return lines


def health_lines(health: dict, width: int, max_issues: int = 3, detail: bool = True) -> list[str]:
    health = health or {}
    tone = tone_of(health)
    lines = ["  " + paint("● ", f"bold {TONE_COLOR[tone]}") + paint(
        health.get("title") or "Unknown", f"bold {TONE_COLOR[tone]}"
    )]
    for part in wrap_text(str(health.get("sub") or ""), max(20, width - 6)):
        lines.append("    " + paint(part, "muted"))
    issues = list(health.get("issues") or [])
    for issue in issues[:max_issues]:
        lines.extend(issue_lines(issue, width, detail=detail))
    if len(issues) > max_issues:
        lines.append("    " + paint(f"+{len(issues) - max_issues} more — open Diagnostics", "dim"))
    return lines


def _log_line_style(line: str) -> str:
    low = line.lower()
    if any(k in low for k in ("traceback", "fatal", "exception", " failed", "error:", "error ", "errno", "denied")):
        return "brightred"
    if any(k in low for k in ("warn", "timeout", "timed out", "retry", "backoff", "unstable")):
        return "yellow"
    if any(k in low for k in ("stream_reset", "fallback", "direct")):
        return "magenta"
    if any(k in low for k in ("rotated", "connected", "success", " ready", "started", "ok ")):
        return "green"
    return "muted"


# ---------------------------------------------------------------------------
# Long-form `status` report
# ---------------------------------------------------------------------------


def _report_section(title: str, width: int = 86) -> str:
    label = f" {title} "
    dash = max(2, width - vlen(label) - 3)
    return "  " + paint("──" + label + "─" * dash, "faint") + "\n"


def _kv(label: str, value: str, label_w: int = 18, indent: int = 4) -> str:
    return " " * indent + paint(pad(label, label_w), "muted") + str(value)


def status_report(state: dict, width: int = 88) -> list[str]:
    """Render a compact human-readable report of the full backend state."""
    state = state or {}
    health = state.get("health") or {}
    warp = state.get("warp") or {}
    services = state.get("services") or {}
    lane = state.get("lane") or {}
    stats = state.get("stats") or {}
    egress = state.get("egress") or {}
    proxy = state.get("proxy") or {}
    probe = state.get("probe") or {}
    repair = state.get("auto_repair") or {}
    db_stats = stats.get("db") or {}

    lines: list[str] = []
    lines.append("  " + paint("◆ " + APP_NAME, "bold brightwhite") + " " + paint("v" + APP_VERSION, "dim"))
    lines.append("")
    tone = tone_of(health)
    lines.append(
        "  " + paint("● ", f"bold {TONE_COLOR[tone]}") + paint(health.get("title") or "Unknown", f"bold {TONE_COLOR[tone]}")
    )
    for part in wrap_text(str(health.get("sub") or ""), width - 6):
        lines.append("    " + paint(part, "muted"))
    for issue in health.get("issues") or []:
        for idx, part in enumerate(issue_lines(issue, width, detail=True)):
            lines.append(part)
        fix = issue.get("fix")
        if fix:
            lines.append(
                "      " + paint("fix: ", "dim") + paint(f"VoidPT fix {fix}", "cyan")
                + paint(f"  ({issue.get('fix_label') or fix})", "muted")
            )
    lines.append("")

    def section(title: str) -> None:
        label = f" {title} "
        dash = max(2, width - vlen(label) - 5)
        lines.append("  " + paint("▌ ", "brightcyan") + paint(title, "bold brightwhite") + " "
                     + paint("─" * max(2, dash - 2), "faint"))

    section("CONNECTION")
    lines.append(_kv("Egress mode", paint(mode_label(egress), "bold brightwhite")))
    lines.append(_kv("WARP", warp_phrase(warp) + (
        paint(f" · adapter {warp.get('adapter_v6') or 'none'}", "muted") if warp.get("adapter_v6") else ""
    )))
    egress_ip = warp.get("egress_v6") or warp.get("egress_ip") or ""
    if egress_ip:
        extra = warp.get("egress_prefix") or ""
        tags = []
        if extra and extra != egress_ip:
            tags.append(f"/64 {extra}")
        if warp.get("is_cf"):
            tags.append("Cloudflare")
        egress_txt = paint(egress_ip, "green") + (paint("  " + " · ".join(tags), "muted") if tags else "")
    elif warp.get("checking_egress"):
        egress_txt = paint("checking…", "cyan")
    else:
        egress_txt = paint("not confirmed", "yellow")
    lines.append(_kv("Public egress", egress_txt))
    lines.append(_kv("Probe", probe_phrase(probe) + paint("  (opencode.ai through the local proxy)", "faint")))
    if egress.get("error"):
        lines.append(_kv("Routing error", paint(str(egress.get("error")), "brightred")))

    section("PROTECTION")
    keeper_ok = bool(services.get("keeper_running"))
    guard_ok = bool(services.get("guard_running"))
    lines.append(_kv("WARP Keeper", (paint("● running", "green") if keeper_ok else paint("○ stopped", "yellow"))
                     + "  " + heartbeat_phrase(services.get("keeper_heartbeat"))
                     + (paint(" · task", "muted") if services.get("keeper_task") else paint(" · no task", "faint"))))
    lines.append(_kv("Zen Guard", (paint("● running", "green") if guard_ok else paint("○ stopped", "yellow"))
                     + "  " + heartbeat_phrase(services.get("guard_heartbeat"))
                     + (paint(" · task", "muted") if services.get("guard_task") else paint(" · no task", "faint"))))
    proxy_up = bool(services.get("proxy_listening"))
    proxy_bits = [
        paint("● listening" if proxy_up else "○ not listening", "green" if proxy_up else "yellow"),
        paint(f"127.0.0.1:{services.get('proxy_port')}", "muted"),
    ]
    if proxy:
        proxy_bits.append(paint(
            f"errors5m {int(proxy.get('errors_5m', 0) or 0)} · resets5m {int(proxy.get('stream_resets_5m', 0) or 0)}",
            "muted",
        ))
        if proxy.get("fallback_active"):
            proxy_bits.append(paint("DIRECT FALLBACK ACTIVE", "bold yellow"))
    lines.append(_kv("Local proxy", " · ".join(proxy_bits)))
    lines.append(_kv("Auto-repair", (paint("● on", "green") if repair.get("enabled", True) else paint("○ off", "muted"))
                     + paint(f" · {repair.get('status') or 'idle'}", "muted")))
    lines.append(_kv("Auto-resume", paint("● on", "green") if services.get("auto_resume") else paint("○ off", "muted")))
    lines.append(_kv("Auto-start", paint("● on", "green") if (services.get("keeper_task") and services.get("guard_task"))
                     else paint("○ off", "muted")))
    lines.append(_kv("Strict mode", paint("● on (fail closed)", "green") if lane.get("strict_mode") else paint("○ off (resilient fallback)", "muted")))
    lines.append(_kv("Firewall", paint("● installed", "green") if services.get("firewall_installed") else paint("○ not installed", "muted")))
    lines.append(_kv("OpenCode wiring",
                     paint("desktop service ", "muted")
                     + (paint("wired", "green") if lane.get("desktop_service_wired") else paint("direct", "yellow"))
                     + paint(" · PATH shim ", "muted")
                     + (paint("wired", "green") if lane.get("path_wired") else paint("not wired", "yellow"))
                     + paint(" · scripts ", "muted")
                     + (paint("installed", "green") if lane.get("scripts_installed") else paint("missing", "brightred"))))

    section("ROTATION & EDGE")
    lines.append(_kv("Rotations", f"{int(stats.get('hops', 0) or 0)} hops"
                     + paint(f" · last {fmt_ts(stats.get('last_hop'))}", "muted")
                     + paint(f" · failed {int(stats.get('failed_hops', 0) or 0)} · blacklist {int(stats.get('blacklist_count', 0) or 0)}", "muted")))
    now = time.time()
    backoff = int(stats.get("backoff_until", 0) or 0)
    guard_state = {}
    try:
        import ouc_common as _oc

        if _oc.GUARD_STATE_FILE.is_file():
            guard_state = json.loads(_oc.GUARD_STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        guard_state = {}
    free_wall = int(guard_state.get("free_wall_until", 0) or 0)
    if free_wall > now:
        lines.append(_kv("Quota pause", paint(f"free limit not following the IP — paused until {fmt_ts(free_wall)}", "yellow")))
    elif backoff > now:
        lines.append(_kv("Quota pause", paint(f"auto-rotation backing off until {fmt_ts(backoff)}", "yellow")))
    pool = lane.get("edge_pool") or []
    lines.append(_kv("Edge", paint("pinned ", "muted") + (lane.get("pinned_edge") or "none")
                     + paint(" · override ", "muted") + str(lane.get("edge_override") or "auto")
                     + paint(f" · pool {len(pool)}", "muted")))

    section("ROUTING FACTS")
    tor_active = bool(egress.get("tor_active"))
    lines.append(_kv("Tor", (paint("● active", "green") if tor_active else paint("○ inactive", "muted"))
                     + paint(f" · {egress.get('tor_target') or 'Not running'}", "muted")))
    cur_total = egress.get("custom_pool_count") or 0
    lines.append(_kv("Custom proxy", paint(f"{egress.get('custom_type') or 'socks5'} · ", "muted")
                     + (str(egress.get("custom_current_node") or "not set") if cur_total else "not set")))
    lines.append(_kv("Clean endpoints", f"{len(egress.get('clean_endpoints') or [])} known WireGuard Anycast endpoints"))

    section("ENVIRONMENT")
    lines.append(_kv("OpenCode CLI", str(lane.get("cli_path") or paint("not found", "yellow"))))
    lines.append(_kv("OpenCode Desktop", str(lane.get("desktop_path") or paint("not found", "muted"))))
    lines.append(_kv("WARP client", str(warp.get("bin") or paint("not found", "yellow"))))
    lines.append(_kv("State folder", str(_state_dir())))
    lines.append(_kv("OpenCode data", f"{int(db_stats.get('projects', 0) or 0)} projects · {int(db_stats.get('sessions', 0) or 0)} sessions · {int(db_stats.get('messages', 0) or 0)} messages"
                     + paint(f" · log {fmt_bytes(stats.get('log_size_bytes', 0))}", "muted")))
    lines.append(_kv("Privileges", "administrator" if services.get("is_admin") else "standard user"))
    return lines


def _state_dir() -> Path:
    try:
        import ouc_common as oc

        return Path(oc.DEST_DIR)
    except Exception:
        if sys.platform == "win32":
            return Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / BRAND
        return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / BRAND


# ---------------------------------------------------------------------------
# Backend loading
# ---------------------------------------------------------------------------

_BACKEND = None


def _backend():
    global _BACKEND
    if _BACKEND is None:
        import avatar_ui  # imported lazily so `logs`/`about` need no heavyweight setup

        _BACKEND = avatar_ui
    return _BACKEND


def _make_api():
    return _backend().AvatarControlApi()


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------


def _print_result(res: object, as_json: bool = False) -> int:
    if not isinstance(res, dict):
        res = {"ok": True, "message": str(res)}
    ok = bool(res.get("ok", True))
    if as_json:
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if ok else 1
    tag = paint("[ OK ]", "bold green") if ok else paint("[FAIL]", "bold brightred")
    print(f"{tag} {res.get('message') or ('Done.' if ok else 'Failed.')}")
    for extra in res.get("messages") or []:
        print(f"       {extra}")
    if "fixed" in res and res.get("fixed"):
        print(paint("       fixed: ", "dim") + ", ".join(str(x) for x in res["fixed"]))
    if "remaining" in res and res.get("remaining"):
        print(paint("       remaining: ", "dim") + "; ".join(str(x) for x in res["remaining"]))
    if "endpoints" in res and isinstance(res.get("endpoints"), list):
        for entry in res["endpoints"]:
            lat = entry.get("latency")
            lat_txt = f"{lat:g} ms" if isinstance(lat, (int, float)) else "timeout"
            print(f"       {pad(str(entry.get('endpoint', '')), 24)} {lat_txt}")
    return 0 if ok else 1


def cmd_status(api, ns) -> int:
    state = api.get_state(force_egress=True)
    if ns.json:
        print(json.dumps(state, indent=2, ensure_ascii=False, default=str))
        return 1 if (state.get("health") or {}).get("status") == "bad" else 0
    wait = max(0.0, float(ns.wait))
    deadline = time.time() + wait
    while time.time() < deadline:
        warp = state.get("warp") or {}
        probe = state.get("probe") or {}
        if not warp.get("checking_egress") and not probe.get("checking"):
            break
        time.sleep(0.2)
        state = api.get_state()
    print("\n".join(status_report(state)))
    status = (state.get("health") or {}).get("status")
    return 1 if status == "bad" else 0


def cmd_watch(api, ns) -> int:
    interval = max(0.5, float(ns.interval))
    interactive = sys.stdout.isatty() and _COLOR
    first = True
    try:
        while True:
            state = api.get_state(force_egress=first)
            if interactive:
                sys.stdout.write("\x1b[2J\x1b[H")
            print("\n".join(status_report(state)))
            print(paint(
                f"\n  updated {time.strftime('%H:%M:%S')} · every {interval:g}s · Ctrl+C to exit",
                "dim",
            ))
            sys.stdout.flush()
            first = False
            time.sleep(interval)
    except KeyboardInterrupt:
        print()
        return 0


def cmd_hop(api, ns) -> int:
    return _print_result(api.hop_now(), ns.json)


def cmd_mode(api, ns) -> int:
    mode = ns.mode.lower()
    if mode == "custom":
        egress = api._get_egress_state()
        proxy = ns.proxy or egress.get("custom_proxy") or "127.0.0.1:10808"
        ptype = (ns.type or egress.get("custom_type") or "socks5").lower()
        res = api.set_egress_mode("custom", proxy, ptype)
    else:
        res = api.set_egress_mode(mode)
    return _print_result(res, ns.json)


def cmd_scope(api, ns) -> int:
    return _print_result(api.set_warp_scope(ns.scope), ns.json)


def cmd_fix(api, ns) -> int:
    if ns.action:
        res = api.fix_issue(ns.action)
    else:
        res = api.fix_everything()
    return _print_result(res, ns.json)


def cmd_worker(api, ns) -> int:
    return _print_result(api.toggle_worker(ns.name, ns.state == "on"), ns.json)


def cmd_workers_restart(api, ns) -> int:
    return _print_result(api.restart_workers(), ns.json)


def cmd_warp(api, ns) -> int:
    action = ns.action
    if action == "connect":
        return _print_result(api.warp_connect(), ns.json)
    if action == "disconnect":
        return _print_result(api.warp_disconnect(), ns.json)
    if action == "repair":
        return _print_result(api.repair_warp_connection(), ns.json)
    state = api.get_state(force_egress=True)
    warp = state.get("warp") or {}
    if ns.json:
        print(json.dumps(warp, indent=2, ensure_ascii=False, default=str))
        return 0
    print(paint("WARP", "bold brightwhite"))
    print(_kv("Status", warp_phrase(warp)))
    print(_kv("Client", str(warp.get("bin") or "not found")))
    print(_kv("Public egress", str(warp.get("egress_v6") or warp.get("egress_ip") or "not confirmed")))
    print(_kv("Adapter IPv6", str(warp.get("adapter_v6") or "none")))
    print(_kv("Rotating", "yes" if warp.get("rotating") else "no"))
    return 0


def cmd_tor(api, ns) -> int:
    action = ns.action
    if action == "on":
        return _print_result(api.toggle_tor_service(True), ns.json)
    if action == "off":
        return _print_result(api.toggle_tor_service(False), ns.json)
    if action == "rotate":
        return _print_result(api.rotate_tor_circuit(), ns.json)
    egress = api._get_egress_state()
    if ns.json:
        print(json.dumps(egress, indent=2, ensure_ascii=False, default=str))
        return 0
    print(paint("Tor", "bold brightwhite"))
    print(_kv("Active", "yes" if egress.get("tor_active") else "no"))
    print(_kv("SOCKS target", str(egress.get("tor_target") or "Not running")))
    print(_kv("Daemon running", "yes" if egress.get("tor_running") else "no"))
    print(_kv("Egress mode", str(egress.get("mode") or "warp")))
    return 0


def cmd_proxy(api, ns) -> int:
    action = ns.action
    if action == "rotate":
        return _print_result(api.rotate_custom_proxy(), ns.json)
    if action == "set":
        res = api.set_egress_mode("custom", ns.address, (ns.type or "socks5").lower())
        return _print_result(res, ns.json)
    if action == "status":
        egress = api._get_egress_state()
        if ns.json:
            print(json.dumps(egress, indent=2, ensure_ascii=False, default=str))
            return 0
        print(paint("Custom proxy pool", "bold brightwhite"))
        print(_kv("Current node", str(egress.get("custom_current_node") or "not set")))
        print(_kv("Pool size", str(egress.get("custom_pool_count") or 0)))
        print(_kv("Protocol", str(egress.get("custom_type") or "socks5")))
        print(_kv("Configured", str(egress.get("custom_proxy") or "not set")))
        print(_kv("Active mode", str(egress.get("mode") or "warp")))
        return 0
    return 2


def cmd_endpoint(api, ns) -> int:
    action = ns.action
    if action == "list":
        from clean_endpoint import KNOWN_CLEAN_ENDPOINTS

        if ns.json:
            print(json.dumps(list(KNOWN_CLEAN_ENDPOINTS), indent=2))
            return 0
        for ep in KNOWN_CLEAN_ENDPOINTS:
            print(f"  {ep}")
        return 0
    if action == "test":
        res = api.test_clean_endpoints(timeout=float(ns.timeout))
        entries = sorted(
            res.get("endpoints") or [],
            key=lambda e: (e.get("latency") is None, e.get("latency") if e.get("latency") is not None else 1e9),
        )
        res["endpoints"] = entries
        if ns.json:
            print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
            return 0
        working = [e for e in entries if e.get("latency") is not None]
        print(paint(f"Clean endpoints — {len(working)}/{len(entries)} responded", "bold brightwhite"))
        for entry in entries:
            lat = entry.get("latency")
            if lat is None:
                print("  " + paint(pad(str(entry.get("endpoint")), 24), "faint") + paint("timeout", "muted"))
            else:
                tone = "green" if lat < 80 else "yellow" if lat < 200 else "brightred"
                print("  " + pad(str(entry.get("endpoint")), 24) + paint(f"{lat:g} ms", tone))
            if entry is working[0] if working else False:
                print(paint("  ↑ fastest — apply with: VoidPT endpoint apply " + str(entry.get("endpoint")), "cyan"))
        return 0
    if action == "apply":
        return _print_result(api.set_clean_endpoint(ns.endpoint), ns.json)
    if action == "reset":
        return _print_result(api.reset_clean_endpoint(), ns.json)
    if action == "heal":
        return _print_result(api.auto_heal_endpoint(), ns.json)
    return 2


def cmd_edge(api, ns) -> int:
    action = ns.action or "status"
    if action == "reroll":
        return _print_result(api.reroll_edge(), ns.json)
    if action == "pin":
        return _print_result(api.set_edge_override(ns.edge), ns.json)
    if action == "pool":
        res = api.refresh_edge_pool()
        if ns.json:
            print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
            return 0 if res.get("ok") else 1
        print(paint(f"Found {len(res.get('pool') or [])} live opencode.ai IPv6 edges", "bold brightwhite"))
        for idx, edge in enumerate(res.get("pool") or []):
            print(f"  {idx + 1:>2}. {edge}")
        return 0 if res.get("ok") else 1
    state = api.get_state(force_egress=False)
    lane = state.get("lane") or {}
    if ns.json:
        print(json.dumps(lane, indent=2, ensure_ascii=False, default=str))
        return 0
    print(paint("Cloudflare edge pool", "bold brightwhite"))
    print(_kv("Pinned edge", str(lane.get("pinned_edge") or "none")))
    print(_kv("Override", str(lane.get("edge_override") or "auto")))
    print(_kv("Pool size", str(len(lane.get("edge_pool") or []))))
    return 0


def _log_paths() -> dict[str, Path]:
    import ouc_common as oc

    return {
        "guard": Path(oc.GUARD_LOG_FILE),
        "keeper": Path(oc.KEEPER_LOG_FILE),
        "opencode": Path(oc.OPENCODE_LOG_FILE),
        "proxy": Path(oc.LANE_DIR / "proxy.log"),
    }


def _tail_file(path: Path, count: int) -> list[str]:
    if not path.is_file():
        return []
    try:
        size = path.stat().st_size
        read_bytes = min(size, 262_144)
        with path.open("rb") as fh:
            if size > read_bytes:
                fh.seek(size - read_bytes)
            text = fh.read(read_bytes).decode("utf-8", errors="replace")
        return text.splitlines()[-count:] if count > 0 else []
    except Exception:
        return []


def cmd_logs(api, ns) -> int:
    paths = _log_paths()
    source = (ns.source or "all").lower()
    if source != "all" and source not in paths:
        print(f"Unknown log source: {source} (choose from {', '.join(paths)} or all)", file=sys.stderr)
        return 2
    if ns.follow:
        if source == "all":
            print("Follow mode needs a single source: guard, keeper, opencode or proxy.", file=sys.stderr)
            return 2
        path = paths[source]
        print(paint(f"Following {path} — Ctrl+C to stop", "dim"))
        try:
            lines = _tail_file(path, ns.lines if ns.lines else 20)
            for line in lines:
                print(paint(line, _log_line_style(line)) if _COLOR else line)
            offset = path.stat().st_size if path.is_file() else 0
            while True:
                time.sleep(0.4)
                if not path.is_file():
                    continue
                size = path.stat().st_size
                if size < offset:
                    offset = 0
                if size > offset:
                    with path.open("rb") as fh:
                        fh.seek(offset)
                        chunk = fh.read(size - offset)
                    offset = size
                    for line in chunk.decode("utf-8", errors="replace").splitlines():
                        print(paint(line, _log_line_style(line)) if _COLOR else line)
                    sys.stdout.flush()
        except KeyboardInterrupt:
            print()
        return 0
    if source != "all":
        sources = [source]
        count = ns.lines or 40
    else:
        sources = ["guard", "keeper", "opencode", "proxy"]
        count = ns.lines or 10
    rc = 0
    for name in sources:
        path = paths[name]
        lines = _tail_file(path, count)
        print(paint(f"── {name} · {path}", "bold brightcyan"))
        if not lines:
            print(paint("   (no log lines yet)", "faint"))
        for line in lines:
            print(paint(line, _log_line_style(line)) if _COLOR else line)
        print()
    return rc


def cmd_doctor(api, ns) -> int:
    import doctor

    return int(doctor.main() or 0)


def cmd_setup(api, ns) -> int:
    res = api.bootstrap_run_step(ns.step or "all")
    if ns.json:
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if res.get("ok") else 1
    ok = bool(res.get("ok"))
    tag = paint("[ OK ]", "bold green") if ok else paint("[FAIL]", "bold brightred")
    print(f"{tag} {res.get('message') or ''}")
    for msg in res.get("messages") or []:
        print("       " + str(msg))
    boot = res.get("bootstrap") or api.get_bootstrap_state()
    print()
    print(paint("Setup steps", "bold brightwhite"))
    for step in boot.get("steps") or []:
        ready = step.get("state") == "ready"
        mark = paint("✓", "bold green") if ready else paint("✗", "bold brightred")
        print(f"  {mark} {pad(str(step.get('title')), 24)} {paint(str(step.get('state')), 'green' if ready else 'yellow')} · {step.get('detail')}")
    return 0 if ok else 1


def cmd_install(api, ns) -> int:
    return _print_result(api.install_or_repair(), ns.json)


def _confirm_or_abort(prompt: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin or not sys.stdin.isatty():
        print("Refusing to continue without a terminal. Re-run with --yes to confirm.", file=sys.stderr)
        return False
    try:
        answer = input(f"{prompt} [y/N] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in ("y", "yes")


def cmd_uninstall(api, ns) -> int:
    if not _confirm_or_abort(
        "Uninstall removes auto-start tasks, shims, proxy overrides and local state. Continue?",
        bool(ns.yes),
    ):
        print(paint("Cancelled.", "muted"))
        return 1
    return _print_result(api.uninstall_all(), ns.json)


def cmd_deep_reset(api, ns) -> int:
    if not _confirm_or_abort(
        "Deep reset clears transient caches and client lockouts, then rotates the egress identity. Continue?",
        bool(ns.yes),
    ):
        print(paint("Cancelled.", "muted"))
        return 1
    return _print_result(api.deep_reset_identity(), ns.json)


def cmd_clear_blacklist(api, ns) -> int:
    return _print_result(api.clear_blacklist(), ns.json)


def cmd_service(api, ns) -> int:
    if ns.action == "restart":
        return _print_result(api.fix_opencode_service(), ns.json)
    return 2


def cmd_launch(api, ns) -> int:
    if ns.target == "desktop":
        return _print_result(api.launch_desktop(), ns.json)
    return _print_result(api.launch_cli(), ns.json)


def cmd_background(api, ns) -> int:
    import background_app

    action = getattr(ns, "action", None) or "start"
    if action == "run":
        return int(background_app.run_background())
    if action == "start":
        res = background_app.ensure_background()
    elif action == "stop":
        res = background_app.stop_background()
    else:
        res = background_app.background_status()
    return _print_result(res, ns.json)


def cmd_about(api, ns) -> int:
    meta = {}
    if api is not None:
        try:
            meta = api.get_app_meta()
        except Exception:
            meta = {}
    name = meta.get("name") or APP_NAME
    version = meta.get("version") or APP_VERSION
    author = meta.get("author") or "limoonsdev"
    credits = meta.get(
        "credits",
        "UI, packaging and desktop shell by limoonsdev. Original Opencode Unlimited "
        "architecture by Avatar (ShadowySphinX).",
    )
    lines = [
        "",
        "  " + paint("◆ " + name, "bold brightwhite") + " " + paint("v" + version, "dim"),
        "  " + paint(str(meta.get("tagline") or "Unlimited sessions. Zero friction."), "muted"),
        "",
        "  " + paint("Interface, packaging & desktop shell", "muted") + "  " + paint(author, "bold brightwhite")
        + "  " + paint(str(meta.get("author_url") or "https://github.com/limoonsdev"), "cyan"),
        "  " + paint("Original engine & architecture      ", "muted") + "  " + paint("Avatar (ShadowySphinX)", "bold brightwhite")
        + "  " + paint(str(meta.get("credits_url") or "https://github.com/ShadowySphinX"), "cyan"),
        "  " + paint("Credits                             ", "muted") + "  " + str(credits),
        "  " + paint("License                             ", "muted") + "  " + str(meta.get("license") or "MIT"),
        "",
        "  " + paint("Terminal control center", "bold brightcyan"),
        "    VoidPT                  open the interactive dashboard (TUI)",
        "    VoidPT status           one-shot health and routing report",
        "    VoidPT help             every command",
        "",
        "  " + paint("State folder", "muted") + "  " + str(_state_dir()),
        "",
    ]
    print("\n".join(lines))
    return 0


def cmd_version(api, ns) -> int:
    if ns.json:
        print(json.dumps({"name": APP_NAME, "version": APP_VERSION}))
    else:
        print(f"{APP_NAME} {APP_VERSION}")
    return 0


def cmd_tui(api, ns) -> int:
    if not (sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty()):
        print("The interactive dashboard needs a terminal. Try: VoidPT status", file=sys.stderr)
        return 2
    configure_color(bool(ns.no_color) or bool(getattr(ns, "no_color_global", False)))
    app = TuiApp(api, refresh=ns.refresh, start_page=ns.page)
    return app.run()


# ---------------------------------------------------------------------------
# Interactive terminal dashboard (TUI)
# ---------------------------------------------------------------------------

_WIN_KEYS = {
    "H": "up",
    "P": "down",
    "K": "left",
    "M": "right",
    "G": "home",
    "O": "end",
    "I": "pgup",
    "Q": "pgdn",
    "S": "delete",
    "R": "insert",
    "\x0f": "shift-tab",
}

# ANSI/VT escape sequences (after the leading ESC) → symbolic key names.
_VT_KEYS = {
    "[A": "up", "[B": "down", "[C": "right", "[D": "left",
    "[H": "home", "[F": "end", "OH": "home", "OF": "end",
    "OA": "up", "OB": "down", "OC": "right", "OD": "left",
    "[Z": "shift-tab",
    "[1~": "home", "[7~": "home", "[4~": "end", "[8~": "end",
    "[5~": "pgup", "[6~": "pgdn", "[3~": "delete",
}
_VT_FINAL_KEYS = {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end"}


def _map_win_scan(code: str) -> str:
    """Map the second character of a Windows special key (prefix 0x00/0xE0)."""
    if not code:
        return ""
    return _WIN_KEYS.get(code.upper(), "")


def _escape_sequence_to_key(seq: str) -> str:
    """Translate the characters after ESC into a symbolic key name."""
    if not seq:
        return "esc"
    if seq in _VT_KEYS:
        return _VT_KEYS[seq]
    if seq.startswith("[") and seq.endswith("~"):
        # Modified forms such as "[5;2~" → pgup
        base = seq[1:].split(";", 1)[0] + "~"
        mapped = _VT_KEYS.get("[" + base)
        if mapped:
            return mapped
    if len(seq) >= 2 and seq[0] in ("[", "O") and seq[-1] in _VT_FINAL_KEYS:
        body = seq[1:-1]
        if seq[0] == "O" or body == "" or all(c.isdigit() or c == ";" for c in body):
            return _VT_FINAL_KEYS[seq[-1]]
    return ""


_SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class KeyReader:
    """Non-blocking keyboard reader returning symbolic key names."""

    #: how long to wait for the scan code that follows a 0x00/0xE0 prefix
    SCAN_WAIT = 0.25
    #: how long a lone ESC waits to see whether an ANSI sequence follows
    ESC_WAIT = 0.05
    #: gap between the characters of one escape sequence
    VT_WAIT = 0.02

    def __init__(self, windows: bool | None = None) -> None:
        self._windows = (sys.platform == "win32") if windows is None else bool(windows)
        self._fd: int | None = None
        self._old_termios = None
        if not self._windows:
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._old_termios = termios.tcgetattr(self._fd)
            tty.setraw(self._fd)

    def close(self) -> None:
        if not self._windows and self._old_termios is not None:
            try:
                import termios

                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._old_termios)
            except Exception:
                pass
            self._old_termios = None

    def read(self, timeout: float = 0.06) -> str | None:
        if self._windows:
            return self._read_windows(timeout)
        return self._read_posix(timeout)

    @staticmethod
    def _wait_windows_char(msvcrt_mod, wait: float) -> str | None:
        """Wait briefly for one more character from the Windows console."""
        end = time.time() + max(0.0, wait)
        while True:
            if msvcrt_mod.kbhit():
                return msvcrt_mod.getwch()
            if time.time() >= end:
                return None
            time.sleep(0.004)

    def _read_windows_escape(self, msvcrt_mod) -> str:
        """Decode ESC — either the Esc key alone or an ANSI sequence (ESC [ A …)."""
        seq = ""
        deadline = time.time() + self.ESC_WAIT
        while len(seq) < 8:
            if msvcrt_mod.kbhit():
                ch = msvcrt_mod.getwch()
                if ch in ("\x00", "\xe0"):
                    # Esc followed by a special key; consume its scan code.
                    self._wait_windows_char(msvcrt_mod, 0.1)
                    return "esc"
                seq += ch
                if seq[0] == "O" and len(seq) >= 2:
                    break
                if seq[0] == "[" and len(seq) >= 2 and "@" <= seq[-1] <= "~":
                    break
                if seq[0] not in ("[", "O"):
                    break
                deadline = time.time() + self.VT_WAIT
                continue
            if time.time() >= deadline:
                break
            time.sleep(0.003)
        return _escape_sequence_to_key(seq)

    def _read_windows(self, timeout: float) -> str | None:
        import msvcrt

        deadline = time.time() + max(0.0, float(timeout))
        while True:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\x00", "\xe0"):
                    # Arrow/Home/End/PgUp…: the scan code is a separate character.
                    # Never test kbhit() only once here: the second character can
                    # lag behind the prefix, or already sit in the CRT buffer where
                    # kbhit() would not report it — which silently dropped every
                    # arrow key press.
                    code = self._wait_windows_char(msvcrt, self.SCAN_WAIT)
                    return _map_win_scan(code or "")
                if ch == "\x1b":
                    return self._read_windows_escape(msvcrt)
                if ch == "\x03":
                    return "ctrl-c"
                if ch in ("\r", "\n"):
                    return "enter"
                if ch == "\t":
                    return "tab"
                if ch in ("\x08", "\x7f"):
                    return "backspace"
                if ch == "\x15":
                    return "ctrl-u"
                if ch == "\x0c":
                    return "ctrl-l"
                return ch
            if time.time() >= deadline:
                return None
            time.sleep(0.008)

    def _read_posix(self, timeout: float) -> str | None:
        import select

        try:
            ready, _, _ = select.select([self._fd], [], [], timeout)
        except Exception:
            return None
        if not ready:
            return None
        try:
            data = os.read(self._fd, 1)  # type: ignore[arg-type]
        except OSError:
            return None
        if not data:
            return None
        if data == b"\x03":
            return "ctrl-c"
        if data == b"\x1b":
            seq = b""
            while len(seq) < 8:
                try:
                    more, _, _ = select.select([self._fd], [], [], 0.012)
                except Exception:
                    break
                if not more:
                    break
                seq += os.read(self._fd, 1)  # type: ignore[arg-type]
            if not seq:
                return "esc"
            mapping = {
                b"[A": "up", b"[B": "down", b"[C": "right", b"[D": "left",
                b"[H": "home", b"[F": "end", b"OH": "home", b"OF": "end",
                b"[Z": "shift-tab", b"[1~": "home", b"[7~": "home",
                b"[4~": "end", b"[8~": "end", b"[5~": "pgup", b"[6~": "pgdn",
                b"[3~": "delete",
            }
            return mapping.get(seq, "")
        if data in (b"\r", b"\n"):
            return "enter"
        if data == b"\t":
            return "tab"
        if data in (b"\x7f", b"\x08"):
            return "backspace"
        if data == b"\x15":
            return "ctrl-u"
        if data == b"\x0c":
            return "ctrl-l"
        return data.decode("utf-8", errors="ignore")


def _item_line(text: str, selected: bool, width: int, indent: int = 2) -> str:
    """One selectable list row. Selected rows are highlighted full-width."""
    prefix = " " * indent
    avail = max(0, width - indent - 2)
    plain = pad(_strip_ansi(text), avail)
    if not _COLOR:
        return prefix + ("> " if selected else "  ") + plain
    if selected:
        return prefix + "\x1b[1;96m▸ \x1b[0m\x1b[1;97;48;5;237m" + plain + "\x1b[0m"
    return prefix + "  " + pad(text, avail)


def _tui_section(title: str, width: int, right: str = "", indent: int = 2) -> str:
    lead = " " * indent + "▌ "
    plain_title = _strip_ansi(title)
    right_plain = _strip_ansi(right)
    reserved = indent + 2 + len(plain_title) + 2 + (len(right_plain) + 2 if right_plain else 0)
    dash = max(1, width - reserved)
    line = " " * indent + paint("▌ ", "brightcyan") + paint(plain_title, "bold brightwhite") + " " + paint("─" * dash, "faint")
    if right_plain:
        line += "  " + right
    return truncate(line, width)


def _hb_text(age: object) -> str:
    if age is None:
        return "no heartbeat yet"
    return f"heartbeat {fmt_age(age)}"


class TuiApp:
    """Full-screen terminal dashboard driving AvatarControlApi."""

    def __init__(self, api, refresh: float = 2.5, start_page: str = "overview") -> None:
        self.api = api
        self.refresh = max(0.5, float(refresh))
        self.page = start_page if start_page in PAGE_ORDER else "overview"
        self.width = 100
        self.height = 30
        self.lock = threading.Lock()
        self.state: dict = {}
        self.state_ts = 0.0
        self.state_err = ""
        self.bootstrap: dict = {}
        self.bootstrap_ts = 0.0
        self.wake = threading.Event()
        self.force_next = True
        self.stop_event = threading.Event()
        self.action_lock = threading.Lock()
        self.busy = ""
        self.busy_started = 0.0
        self.toast: dict | None = None
        self.sel = {p: 0 for p in PAGE_ORDER}
        self.scroll = {p: 0 for p in PAGE_ORDER}
        self.clean_results: list[dict] | None = None
        self.log_idx = 0
        self.log_back = 0
        self.modal: dict | None = None
        self.out = sys.stdout
        self._frame_count = 0

    # -- background state polling ------------------------------------------------

    def _poll_state(self) -> None:
        force = True
        while not self.stop_event.is_set():
            try:
                st = self.api.get_state(force_egress=force)
                with self.lock:
                    self.state = st
                    self.state_ts = time.time()
                    self.state_err = ""
                now = time.time()
                if force or not self.bootstrap or (now - self.bootstrap_ts) > 8.0:
                    try:
                        self.bootstrap = self.api.get_bootstrap_state()
                        self.bootstrap_ts = now
                    except Exception:
                        pass
            except Exception as exc:
                with self.lock:
                    self.state_err = f"{type(exc).__name__}: {exc}"
            force = False
            self.wake.wait(self.refresh)
            self.wake.clear()
            if self.force_next:
                force = True
                self.force_next = False

    # -- toasts, background actions, modals --------------------------------------

    def _toast(self, ok: bool, text: str) -> None:
        self.toast = {
            "ok": bool(ok),
            "text": str(text),
            "expires": time.time() + (20.0 if not ok else 9.0),
        }

    def _start_action(self, label: str, fn) -> None:
        with self.action_lock:
            if self.busy:
                self._toast(False, f"Still running: {self.busy} — wait for it to finish.")
                return
            self.busy = label
            self.busy_started = time.time()

        def _worker() -> None:
            try:
                res = fn()
                if not isinstance(res, dict):
                    res = {"ok": True, "message": str(res)}
            except Exception as exc:
                res = {"ok": False, "message": f"{type(exc).__name__}: {exc}"}
            ok = bool(res.get("ok", True))
            self._toast(ok, str(res.get("message") or ("Done." if ok else "Failed.")))
            self.force_next = True
            self.wake.set()
            with self.action_lock:
                self.busy = ""

        threading.Thread(target=_worker, daemon=True, name="ouc-cli-action").start()

    def _act(self, label: str, fn) -> None:
        self._start_action(label, fn)

    def _prompt(self, label: str, initial: str, on_submit) -> None:
        self.modal = {"kind": "prompt", "label": label, "value": str(initial or ""), "on_submit": on_submit}

    def _confirm(self, text: str, on_yes) -> None:
        self.modal = {"kind": "confirm", "text": text, "on_yes": on_yes}

    def _open_pager(self, title: str, lines: list[str]) -> None:
        self.modal = {"kind": "pager", "title": title, "lines": list(lines), "scroll": 0}

    # -- common actions -----------------------------------------------------------

    def _do_hop(self) -> None:
        self._act("Rotating egress identity…", self.api.hop_now)

    def _do_warp_toggle(self) -> None:
        warp = (self.state or {}).get("warp") or {}
        if warp.get("connected"):
            self._act("Disconnecting WARP…", self.api.warp_disconnect)
        else:
            self._act("Connecting WARP…", self.api.warp_connect)

    def _do_fix_all(self) -> None:
        self._act("Running every recommended fix…", self.api.fix_everything)

    def _background_toggle(self, enable: bool) -> dict:
        import background_app

        return background_app.ensure_background() if enable else background_app.stop_background()

    def _do_refresh(self) -> None:
        self.force_next = True
        self.wake.set()
        self._toast(True, "Refreshing state…")

    def _switch_mode(self, mode: str) -> None:
        if mode == "custom":
            egress = (self.state or {}).get("egress") or {}
            proxy = str(egress.get("custom_proxy") or "127.0.0.1:10808")
            ptype = str(egress.get("custom_type") or "socks5")
            self._act(
                f"Switching egress to CUSTOM ({proxy})…",
                lambda: self.api.set_egress_mode("custom", proxy, ptype),
            )
        else:
            self._act(f"Switching egress to {mode.upper()}…", lambda m=mode: self.api.set_egress_mode(m))

    def _submit_custom_proxy(self, text: str) -> None:
        raw = (text or "").strip()
        if not raw:
            self._toast(False, "No proxy address entered.")
            return
        egress = (self.state or {}).get("egress") or {}
        ptype = str(egress.get("custom_type") or "socks5").lower()
        parts = raw.split()
        if len(parts) >= 2 and parts[-1].lower() in ("socks5", "http", "https"):
            ptype = "http" if parts[-1].lower() == "https" else parts[-1].lower()
            raw = " ".join(parts[:-1])
        self._act(
            f"Setting custom proxy to {raw} ({ptype})…",
            lambda: self.api.set_egress_mode("custom", raw, ptype),
        )

    def _do_test_endpoints(self) -> None:
        def _fn() -> dict:
            res = self.api.test_clean_endpoints(timeout=1.2)
            entries = sorted(
                res.get("endpoints") or [],
                key=lambda e: (e.get("latency") is None, e.get("latency") if e.get("latency") is not None else 1e9),
            )
            self.clean_results = entries
            alive = sum(1 for e in entries if e.get("latency") is not None)
            res["endpoints"] = entries
            res["message"] = f"Benchmarked {len(entries)} endpoints; {alive} responded."
            return res

        self._act("Benchmarking clean endpoints (ping)…", _fn)

    def _run_doctor(self) -> None:
        def _fn() -> dict:
            import doctor

            buf = io.StringIO()
            real_out = sys.stdout
            try:
                sys.stdout = buf
                rc = doctor.main()
            finally:
                sys.stdout = real_out
            text = _strip_ansi(buf.getvalue()).rstrip("\n")
            self._open_pager("Doctor", text.splitlines())
            return {"ok": int(rc or 0) == 0, "message": "Doctor finished — output opened in the pager (Esc closes)."}

        self._act("Running doctor…", _fn)

    # -- selectable items per page ------------------------------------------------

    def _overview_items(self, state: dict | None = None) -> list[dict]:
        state = state or self.state or {}
        warp = state.get("warp") or {}
        health = state.get("health") or {}
        items: list[dict] = []
        bad_issue = next(
            (i for i in health.get("issues") or [] if i.get("fix") and i.get("level") == "bad"), None
        )
        if bad_issue:
            fix = str(bad_issue.get("fix"))
            title = str(bad_issue.get("title") or fix)
            items.append({
                "id": f"fix:{fix}",
                "label": f"Fix: {title}",
                "hint": str(bad_issue.get("fix_label") or "fix"),
                "run": lambda f=fix, t=title: self._act(f"Fixing: {t}…", lambda: self.api.fix_issue(f)),
            })
        items.extend([
            {"id": "hop", "label": "Rotate now", "hint": "new exit identity", "run": self._do_hop},
            {"id": "warp", "label": "WARP disconnect" if warp.get("connected") else "WARP connect",
             "hint": "tunnel", "run": self._do_warp_toggle},
            {"id": "fixall", "label": "Fix everything", "hint": "auto-repair issues", "run": self._do_fix_all},
            {"id": "desktop", "label": "Launch Desktop", "hint": "OpenCode app",
             "run": lambda: self._act("Launching OpenCode Desktop…", self.api.launch_desktop)},
            {"id": "cli", "label": "Launch CLI", "hint": "opencode terminal",
             "run": lambda: self._act("Opening OpenCode CLI terminal…", self.api.launch_cli)},
            {"id": "refresh", "label": "Refresh", "hint": "re-check now", "run": self._do_refresh},
        ])
        return items

    def _routing_items(self, state: dict | None = None) -> list[dict]:
        state = state or self.state or {}
        egress = state.get("egress") or {}
        lane = state.get("lane") or {}
        warp = state.get("warp") or {}
        cur_mode = str(egress.get("mode") or "warp")
        scope = str(egress.get("warp_scope") or ("tun" if sys.platform == "win32" else "isolated"))
        tor_active = bool(egress.get("tor_active"))
        items: list[dict] = []
        for mid, name, desc in (
            ("warp", "Cloudflare WARP", "rotate public IPv6 /64 via WARP"),
            ("clean", "Clean Endpoint", "WireGuard Anycast endpoint"),
            ("tor", "Tor Network", "3-hop circuit, fresh IPv4 exit"),
            ("custom", "Custom Proxy Pool", "SOCKS5 / HTTP proxy nodes"),
        ):
            mark = "●" if mid == cur_mode else "○"
            items.append({
                "id": f"mode:{mid}", "group": "mode", "label": f"{mark} {name}", "desc": desc,
                "run": lambda m=mid: self._switch_mode(m),
            })
        for sid, name, desc in (
            ("tun", "Full System TUN", "system-wide WARP tunnel"),
            ("isolated", "App-Only (isolated)", "keep host routing / SSH intact"),
        ):
            mark = "●" if sid == scope else "○"
            items.append({
                "id": f"scope:{sid}", "group": "scope", "label": f"{mark} {name}", "desc": desc,
                "run": lambda s=sid: self._act(f"Setting WARP scope to {s}…", lambda: self.api.set_warp_scope(s)),
            })
        items.append({
            "id": "warp:toggle", "group": "warp",
            "label": "Disconnect WARP" if warp.get("connected") else "Connect WARP",
            "desc": "tunnel power", "run": self._do_warp_toggle,
        })
        items.append({
            "id": "warp:repair", "group": "warp", "label": "Repair WARP connection",
            "desc": "renew session keys, keep registration",
            "run": lambda: self._act("Repairing WARP connection…", self.api.repair_warp_connection),
        })
        items.append({
            "id": "tor:toggle", "group": "tor",
            "label": "Stop Tor daemon" if tor_active else "Start Tor daemon",
            "desc": str(egress.get("tor_target") or "127.0.0.1:9050"),
            "run": lambda: self._act(
                "Stopping Tor…" if tor_active else "Starting portable Tor…",
                lambda: self.api.toggle_tor_service(not tor_active),
            ),
        })
        items.append({
            "id": "tor:rotate", "group": "tor", "label": "New Tor circuit",
            "desc": "SIGNAL NEWNYM + verify new exit",
            "run": lambda: self._act("Requesting a new Tor circuit…", self.api.rotate_tor_circuit),
        })
        items.append({
            "id": "custom:next", "group": "custom", "label": "Next proxy node",
            "desc": str(egress.get("custom_current_node") or "not configured"),
            "run": lambda: self._act("Switching to the next proxy node…", self.api.rotate_custom_proxy),
        })
        items.append({
            "id": "custom:set", "group": "custom", "label": "Set custom proxy address…",
            "desc": str(egress.get("custom_proxy") or "127.0.0.1:10808"),
            "run": lambda: self._prompt(
                "Custom proxy (host:port[,host:port…] [socks5|http]):",
                str(egress.get("custom_proxy") or "127.0.0.1:10808"),
                self._submit_custom_proxy,
            ),
        })
        items.append({
            "id": "edge:reroll", "group": "edge", "label": "Re-roll Cloudflare edge",
            "desc": f"current {lane.get('pinned_edge') or 'auto'}",
            "run": lambda: self._act("Re-rolling Cloudflare edge…", self.api.reroll_edge),
        })
        items.append({
            "id": "edge:pin", "group": "edge", "label": "Pin edge address…",
            "desc": f"override {lane.get('edge_override') or 'auto'}",
            "run": lambda: self._prompt(
                "Pin Cloudflare edge IP (or 'auto'):",
                str(lane.get("edge_override") or "auto"),
                lambda text: self._act(
                    f"Pinning edge to {((text or '').strip() or 'auto')}…",
                    lambda: self.api.set_edge_override((text or "").strip() or "auto"),
                ),
            ),
        })
        items.append({
            "id": "edge:pool", "group": "edge", "label": "Refresh edge pool",
            "desc": f"{len(lane.get('edge_pool') or [])} live edges cached",
            "run": lambda: self._act("Fetching live opencode.ai IPv6 edges…", self.api.refresh_edge_pool),
        })
        items.append({
            "id": "clean:test", "group": "clean", "label": "Benchmark clean endpoints",
            "desc": "ping every known WireGuard endpoint",
            "run": self._do_test_endpoints,
        })
        results = self.clean_results or []
        fastest = next((r for r in results if r.get("latency") is not None), None)
        items.append({
            "id": "clean:fastest", "group": "clean", "label": "Apply fastest endpoint",
            "desc": f"{fastest['endpoint']} ({fastest['latency']:g} ms)" if fastest else "run benchmark first",
            "run": lambda: self._act(
                f"Applying {fastest['endpoint']}…", lambda: self.api.set_clean_endpoint(fastest["endpoint"])
            ) if fastest else self._toast(False, "Run 'Benchmark clean endpoints' first."),
        })
        items.append({
            "id": "clean:heal", "group": "clean", "label": "Auto-heal endpoint",
            "desc": "benchmark + apply the fastest",
            "run": lambda: self._act("Auto-healing WARP endpoint…", self.api.auto_heal_endpoint),
        })
        items.append({
            "id": "clean:reset", "group": "clean", "label": "Reset endpoint to default",
            "desc": "official Anycast + WireGuard",
            "run": lambda: self._act("Resetting WARP endpoint…", self.api.reset_clean_endpoint),
        })
        for entry in results:
            ep = str(entry.get("endpoint") or "")
            lat = entry.get("latency")
            if lat is None:
                continue
            items.append({
                "id": f"clean:apply:{ep}", "group": "endpoints",
                "label": f"Apply {ep}", "desc": f"{lat:g} ms",
                "run": lambda e=ep: self._act(f"Applying endpoint {e}…", lambda: self.api.set_clean_endpoint(e)),
            })
        return items

    def _protection_items(self, state: dict | None = None) -> list[dict]:
        state = state or self.state or {}
        services = state.get("services") or {}
        lane = state.get("lane") or {}
        repair = state.get("auto_repair") or {}
        stats = state.get("stats") or {}
        keeper = bool(services.get("keeper_running"))
        guard = bool(services.get("guard_running"))
        autostart = bool(services.get("keeper_task") and services.get("guard_task"))
        background = bool(services.get("background_running"))
        auto_repair = bool(repair.get("enabled", True))
        auto_resume = bool(services.get("auto_resume"))
        desktop_proxy = bool(lane.get("desktop_service_wired"))
        strict = bool(lane.get("strict_mode"))
        firewall = bool(services.get("firewall_installed"))
        blacklist_count = int(stats.get("blacklist_count", 0) or 0)
        return [
            {"id": "keeper", "group": "switch", "label": "WARP Keeper", "on": keeper,
             "desc": "tunnel + local proxy · " + _hb_text(services.get("keeper_heartbeat")),
             "run": lambda: self._act(("Stopping" if keeper else "Starting") + " WARP Keeper…",
                                      lambda: self.api.toggle_worker("keeper", not keeper))},
            {"id": "guard", "group": "switch", "label": "Zen Guard", "on": guard,
             "desc": "quota watcher + auto rotation · " + _hb_text(services.get("guard_heartbeat")),
             "run": lambda: self._act(("Stopping" if guard else "Starting") + " Zen Guard…",
                                      lambda: self.api.toggle_worker("guard", not guard))},
            {"id": "auto-repair", "group": "switch", "label": "Auto-repair", "on": auto_repair,
             "desc": "safe reconnect when the route drops",
             "run": lambda: self._act("Toggling auto-repair…", lambda: self.api.toggle_auto_repair(not auto_repair))},
            {"id": "auto-resume", "group": "switch", "label": "Auto-resume", "on": auto_resume,
             "desc": "send 'continue' after a rotation",
             "run": lambda: self._act("Toggling auto-resume…", lambda: self.api.toggle_auto_resume(not auto_resume))},
            {"id": "desktop-proxy", "group": "switch", "label": "OpenCode Desktop proxy", "on": desktop_proxy,
             "desc": "wire service.json to 127.0.0.1:41987",
             "run": lambda: self._act("Toggling desktop service proxy…",
                                      lambda: self.api.toggle_desktop_service_proxy(not desktop_proxy))},
            {"id": "autostart", "group": "switch", "label": "Auto-start at logon", "on": autostart,
             "desc": "logon scheduled tasks for keeper + guard",
             "run": lambda: self._act("Updating logon tasks…", lambda: self.api.toggle_autostart(not autostart))},
            {"id": "background", "group": "switch", "label": "Background daemon", "on": background,
             "desc": "headless auto-repair watcher (CLI/TUI only)",
             "run": lambda: self._act(("Stopping" if background else "Starting") + " background daemon…",
                                      lambda: self._background_toggle(not background))},
            {"id": "strict", "group": "switch", "label": "Strict fail-closed mode", "on": strict,
             "desc": "fail requests instead of direct fallback",
             "run": lambda: self._act("Toggling strict mode…", lambda: self.api.toggle_strict_mode(not strict))},
            {"id": "firewall", "group": "switch", "label": "Firewall kill-switch", "on": firewall,
             "desc": "block public egress for opencode-cli.exe · may prompt UAC",
             "run": lambda: self._act("Updating firewall rule…", lambda: self.api.toggle_firewall(not firewall))},
            {"id": "workers-restart", "group": "maint", "label": "Restart workers",
             "desc": "redeploy scripts, restart keeper + guard",
             "run": lambda: self._act("Restarting keeper and guard…", self.api.restart_workers)},
            {"id": "fix-all", "group": "maint", "label": "Fix everything", "desc": "run every recommended fix",
             "run": self._do_fix_all},
            {"id": "repair-warp", "group": "maint", "label": "Repair WARP connection",
             "desc": "rotate session keys, reconnect",
             "run": lambda: self._act("Repairing WARP connection…", self.api.repair_warp_connection)},
            {"id": "service", "group": "maint", "label": "Restart OpenCode service",
             "desc": "fix port/route conflicts + re-wire proxy",
             "run": lambda: self._act("Restarting OpenCode service…", self.api.fix_opencode_service)},
            {"id": "blacklist", "group": "maint", "label": "Clear /64 blacklist",
             "desc": f"{blacklist_count} prefixes remembered",
             "run": lambda: self._act("Clearing /64 blacklist…", self.api.clear_blacklist)},
            {"id": "deep-reset", "group": "danger", "label": "Deep reset identity…",
             "desc": "clear caches + lockouts, rotate IP (chats kept)",
             "run": lambda: self._confirm(
                 "Deep reset clears transient caches and client lockouts, then rotates the egress identity. Chats are kept. Continue?",
                 lambda: self._act("Deep resetting identity…", self.api.deep_reset_identity),
             )},
            {"id": "uninstall", "group": "danger", "label": "Uninstall protection…",
             "desc": "remove tasks, shims, overrides and state",
             "run": lambda: self._confirm(
                 "Uninstall removes auto-start tasks, shims, proxy overrides and local state. Continue?",
                 lambda: self._act("Uninstalling protection…", self.api.uninstall_all),
             )},
        ]

    def _diagnostics_items(self, state: dict | None = None) -> list[dict]:
        state = state or self.state or {}
        health = state.get("health") or {}
        items: list[dict] = []
        for idx, issue in enumerate(health.get("issues") or []):
            fix = issue.get("fix")
            if not fix:
                continue
            fix = str(fix)
            title = str(issue.get("title") or fix)
            items.append({
                "id": f"issue:{idx}:{fix}", "group": "issues",
                "label": f"Fix: {title}", "desc": str(issue.get("fix_label") or fix),
                "run": lambda f=fix, t=title: self._act(f"Fixing: {t}…", lambda: self.api.fix_issue(f)),
            })
        items.extend([
            {"id": "doctor", "group": "tools", "label": "Run doctor",
             "desc": "full WARP / keeper / guard / shim check", "run": self._run_doctor},
            {"id": "fix-all", "group": "tools", "label": "Fix everything",
             "desc": "run every recommended fix", "run": self._do_fix_all},
            {"id": "service", "group": "tools", "label": "Restart OpenCode service",
             "desc": "clear lockouts + restart + re-wire",
             "run": lambda: self._act("Restarting OpenCode service…", self.api.fix_opencode_service)},
            {"id": "blacklist", "group": "tools", "label": "Clear /64 blacklist",
             "desc": "forget rotated prefixes",
             "run": lambda: self._act("Clearing /64 blacklist…", self.api.clear_blacklist)},
            {"id": "pool", "group": "tools", "label": "Refresh edge pool",
             "desc": "resolve live opencode.ai IPv6 edges",
             "run": lambda: self._act("Fetching live opencode.ai IPv6 edges…", self.api.refresh_edge_pool)},
            {"id": "refresh", "group": "tools", "label": "Refresh state",
             "desc": "re-run egress + probe checks", "run": self._do_refresh},
        ])
        return items

    def _setup_items(self, state: dict | None = None) -> list[dict]:
        boot = self.bootstrap or {}
        items: list[dict] = [
            {"id": "setup:all", "group": "steps", "label": "Run all setup steps",
             "desc": "core → opencode → warp → configure",
             "run": lambda: self._act("Running every setup step…", lambda: self.api.bootstrap_run_step("all"))},
        ]
        for step in boot.get("steps") or []:
            sid = str(step.get("id") or "")
            title = str(step.get("title") or sid)
            ready = step.get("state") == "ready"
            items.append({
                "id": f"setup:{sid}", "group": "steps", "label": f"Run step: {title}",
                "desc": "ready · re-run" if ready else "missing",
                "run": lambda s=sid, t=title: self._act(
                    f"Running setup step: {t}…", lambda: self.api.bootstrap_run_step(s)
                ),
            })
        items.extend([
            {"id": "install", "group": "actions", "label": "Install / Repair everything",
             "desc": "shims, PATH, tasks, WARP, proxy",
             "run": lambda: self._act("Installing / repairing…", self.api.install_or_repair)},
            {"id": "launch-desktop", "group": "actions", "label": "Launch OpenCode Desktop",
             "desc": "through the proxy lane",
             "run": lambda: self._act("Launching OpenCode Desktop…", self.api.launch_desktop)},
            {"id": "launch-cli", "group": "actions", "label": "Launch OpenCode CLI",
             "desc": "new terminal via Zen Lane",
             "run": lambda: self._act("Opening OpenCode CLI terminal…", self.api.launch_cli)},
            {"id": "service", "group": "actions", "label": "Restart OpenCode service",
             "desc": "fix port conflicts + re-wire",
             "run": lambda: self._act("Restarting OpenCode service…", self.api.fix_opencode_service)},
            {"id": "about", "group": "actions", "label": "About & credits",
             "desc": "version, authors, license", "run": self._open_about},
            {"id": "uninstall", "group": "actions", "label": "Uninstall protection…",
             "desc": "remove tasks, shims, overrides, state",
             "run": lambda: self._confirm(
                 "Uninstall removes auto-start tasks, shims, proxy overrides and local state. Continue?",
                 lambda: self._act("Uninstalling protection…", self.api.uninstall_all),
             )},
        ])
        return items

    def _items_for(self, page: str, state: dict | None = None) -> list[dict]:
        if page == "overview":
            return self._overview_items(state)
        if page == "routing":
            return self._routing_items(state)
        if page == "protection":
            return self._protection_items(state)
        if page == "diagnostics":
            return self._diagnostics_items(state)
        if page == "setup":
            return self._setup_items(state)
        return []

    # === TUI-RENDER ===

    def _open_about(self) -> None:
        meta: dict = {}
        try:
            meta = self.api.get_app_meta() or {}
        except Exception:
            meta = {}
        lines = [
            f"{meta.get('name') or APP_NAME}  v{meta.get('version') or APP_VERSION}",
            str(meta.get("tagline") or "Unlimited sessions. Zero friction."),
            "",
            "Interface, packaging & desktop shell",
            f"  {meta.get('author') or 'limoonsdev'}  {meta.get('author_url') or 'https://github.com/limoonsdev'}",
            "Original engine & architecture",
            f"  Avatar (ShadowySphinX)  {meta.get('credits_url') or 'https://github.com/ShadowySphinX'}",
            f"License: {meta.get('license') or 'MIT'}",
            "",
            str(meta.get("credits") or ""),
        ]
        self._open_pager("About & credits", lines)

    def _open_help(self) -> None:
        self.modal = {"kind": "help", "title": "Help — keys & commands", "lines": _HELP_LINES, "scroll": 0}

    # -- layout helpers ----------------------------------------------------------

    def _dims(self) -> tuple[int, int]:
        try:
            size = shutil.get_terminal_size((100, 30))
            w = max(60, int(size.columns))
            h = max(14, int(size.lines))
        except Exception:
            w, h = 100, 30
        return w, h

    def _pair(self, width: int, ll: str, lv: str, rl: str, rv: str) -> list[str]:
        lab_w = 12
        if width < 92:
            a = "  " + paint(pad(ll, lab_w), "muted") + lv
            b = "  " + paint(pad(rl, lab_w), "muted") + rv
            return [truncate(a, width), truncate(b, width)]
        col = (width - 5) // 2
        left = paint(pad(ll, lab_w), "muted") + lv
        right = paint(pad(rl, lab_w), "muted") + rv
        return ["  " + pad(left, col) + "   " + truncate(right, max(8, width - col - 5))]

    def _top_bar(self, health: dict, width: int, state_ts: float) -> str:
        if not self.state:
            title = "Loading…"
        else:
            title = str(health.get("title") or "State ready")
        age_txt = fmt_age(time.time() - state_ts) if state_ts else "starting"
        right = f"{title} · {age_txt} · {time.strftime('%H:%M:%S')} "
        left = f" ◆ {APP_NAME} v{APP_VERSION}"
        if len(left) + len(right) + 1 > width:
            avail = max(0, width - len(right) - 1)
            left = left[:avail]
        gap = max(1, width - len(left) - len(right))
        if _COLOR:
            return f"\x1b[1;97;48;5;236m{left}{' ' * gap}{right}\x1b[0m"
        return left + " " * gap + right

    def _tabs_bar(self, width: int, state: dict) -> str:
        issues_n = len(((state or {}).get("health") or {}).get("issues") or [])
        boot = self.bootstrap or {}
        parts: list[str] = []
        for i, pg in enumerate(PAGE_ORDER):
            label = PAGE_LABELS[pg]
            if pg == "diagnostics" and issues_n:
                label += f" ({issues_n})"
            if pg == "setup" and boot.get("needs_setup"):
                label += " •"
            if pg == self.page:
                token = f" {i + 1} {label} "
                parts.append(paint(token, "bold brightwhite bg-tab") if _COLOR else f"[{i + 1} {label}]")
            else:
                parts.append(paint(f" {i + 1} {label} ", "muted"))
        line = " " + " ".join(parts)
        for hint in (paint("? help · q quit", "faint"), paint("? help", "faint")):
            if vlen(line) + vlen(hint) + 2 <= width:
                line += " " * (width - vlen(line) - vlen(hint)) + hint
                break
        return truncate(line, width)

    def _window(self, lines: list[str], mapping: list[int], sel: int, body_h: int, page: str) -> list[str]:
        if body_h <= 0:
            return []
        total = len(lines)
        if total <= body_h:
            self.scroll[page] = 0
            return lines + [""] * (body_h - total)
        offset = int(self.scroll.get(page, 0) or 0)
        offset = max(0, min(offset, total - body_h))
        if mapping:
            sel = max(0, min(sel, len(mapping) - 1))
            target = mapping[sel]
            margin = 1 if body_h >= 10 else 0
            if target < offset + margin:
                offset = target - margin
            elif target > offset + body_h - 1 - margin:
                offset = target - body_h + 1 + margin
        offset = max(0, min(offset, total - body_h))
        self.scroll[page] = offset
        return lines[offset:offset + body_h]

    _GROUP_TITLES = {
        "mode": "EGRESS MODE",
        "scope": "WARP SCOPE",
        "warp": "WARP TUNNEL",
        "tor": "TOR NETWORK",
        "custom": "CUSTOM PROXY POOL",
        "edge": "CLOUDFLARE EDGE",
        "clean": "CLEAN ENDPOINTS",
        "endpoints": "ENDPOINT BENCHMARK RESULTS",
        "switch": "WORKERS & PROTECTION",
        "maint": "MAINTENANCE",
        "danger": "DANGER ZONE",
        "issues": "RECOMMENDED FIXES",
        "tools": "TOOLS",
        "steps": "ONBOARDING STEPS",
        "actions": "ACTIONS",
    }

    def _render_items(self, items: list[dict], page: str, width: int) -> tuple[list[str], list[int]]:
        lines: list[str] = []
        mapping: list[int] = []
        sel = int(self.sel.get(page, 0) or 0)
        if items:
            sel = max(0, min(sel, len(items) - 1))
        self.sel[page] = sel
        last_group = None
        for idx, it in enumerate(items):
            grp = it.get("group")
            if grp and grp != last_group:
                title = self._GROUP_TITLES.get(str(grp), str(grp).replace("_", " ").upper())
                if lines:
                    lines.append("")
                lines.append(_tui_section(title, width))
            label = str(it.get("label") or "")
            desc = str(it.get("desc") or "")
            hint = str(it.get("hint") or "")
            if "on" in it:
                pill = paint("● ON", "bold green") if it.get("on") else paint("○ OFF", "muted")
                text = pill + " " + paint(label, "brightwhite")
            else:
                text = paint(label, "brightwhite")
            if desc:
                text += paint("   " + desc, "muted")
            if hint:
                text += paint("   " + hint, "faint")
            mapping.append(len(lines))
            lines.append(_item_line(text, idx == sel, width))
            last_group = grp
        return lines, mapping

    # -- page bodies -------------------------------------------------------------

    def _body_overview(self, state: dict, width: int) -> tuple[list[str], list[int]]:
        warp = state.get("warp") or {}
        services = state.get("services") or {}
        lane = state.get("lane") or {}
        stats = state.get("stats") or {}
        egress = state.get("egress") or {}
        probe = state.get("probe") or {}
        repair = state.get("auto_repair") or {}
        health = state.get("health") or {}

        lines: list[str] = []
        checked = fmt_age(time.time() - self.state_ts) if self.state_ts else "never"
        lines.append(_tui_section("STATUS", width, right=f"checked {checked}"))
        max_issues = 2 if self.height >= 28 else 1
        lines.extend(health_lines(health, width, max_issues=max_issues, detail=False))
        lines.append("")

        lines.append(_tui_section("CONNECTION", width))
        ip = warp.get("egress_v6") or warp.get("egress_ip") or ""
        if ip:
            ip_txt = paint(str(ip), "green")
            if warp.get("is_cf"):
                ip_txt += paint("  CF", "muted")
        elif warp.get("checking_egress"):
            ip_txt = paint("checking…", "cyan")
        else:
            ip_txt = paint("not confirmed", "yellow")
        lines.extend(self._pair(
            width, "Egress", paint(mode_label(egress), "bold brightwhite"), "WARP", warp_phrase(warp),
        ))
        lines.extend(self._pair(width, "Egress IP", ip_txt, "Probe", probe_phrase(probe)))
        if egress.get("error"):
            lines.append("  " + paint("Routing error: ", "muted") + paint(truncate(str(egress.get("error")), max(10, width - 20)), "brightred"))
        lines.append("")

        lines.append(_tui_section("PROTECTION", width))
        keeper = bool(services.get("keeper_running"))
        guard = bool(services.get("guard_running"))
        proxy_up = bool(services.get("proxy_listening"))
        autostart = bool(services.get("keeper_task") and services.get("guard_task"))
        k_txt = (paint("● running", "green") if keeper else paint("○ stopped", "yellow")) + paint(" · " + _hb_text(services.get("keeper_heartbeat")), "muted")
        g_txt = (paint("● running", "green") if guard else paint("○ stopped", "yellow")) + paint(" · " + _hb_text(services.get("guard_heartbeat")), "muted")
        p_txt = (paint("● listening", "green") if proxy_up else paint("○ not listening", "yellow")) + paint(f" :{services.get('proxy_port')}", "muted")
        repair_txt = (paint("● on", "green") if repair.get("enabled", True) else paint("○ off", "muted")) + paint(f" · {repair.get('status') or 'idle'}", "muted")
        lines.extend(self._pair(width, "Keeper", k_txt, "Guard", g_txt))
        lines.extend(self._pair(width, "Local proxy", p_txt, "Auto-repair", repair_txt))
        lines.extend(self._pair(
            width,
            "Auto-resume", paint("● on", "green") if services.get("auto_resume") else paint("○ off", "muted"),
            "Strict", paint("● on", "green") if lane.get("strict_mode") else paint("○ off", "muted"),
        ))
        lines.extend(self._pair(
            width,
            "Auto-start", paint("● on", "green") if autostart else paint("○ off", "muted"),
            "Firewall", paint("● installed", "green") if services.get("firewall_installed") else paint("○ not installed", "muted"),
        ))
        wiring = (
            paint("desktop ", "muted") + (paint("wired", "green") if lane.get("desktop_service_wired") else paint("direct", "yellow"))
            + paint(" · PATH ", "muted") + (paint("wired", "green") if lane.get("path_wired") else paint("not wired", "yellow"))
            + paint(" · scripts ", "muted") + (paint("installed", "green") if lane.get("scripts_installed") else paint("missing", "brightred"))
            + paint(" · daemon ", "muted") + (paint("running", "green") if services.get("background_running") else paint("off", "muted"))
        )
        lines.append("  " + paint(pad("OpenCode", 12), "muted") + wiring)
        lines.append("")

        lines.append(_tui_section("ACTIVITY", width))
        hops = int(stats.get("hops", 0) or 0)
        last_hop = int(stats.get("last_hop", 0) or 0)
        last_txt = fmt_age(time.time() - last_hop) if last_hop else "never"
        act = (
            paint(f"{hops} hops", "brightwhite")
            + paint(" · last ", "muted") + paint(last_txt, "muted")
            + paint(" · failed ", "muted") + str(int(stats.get("failed_hops", 0) or 0))
            + paint(" · blacklist ", "muted") + str(int(stats.get("blacklist_count", 0) or 0))
            + paint(" · logs ", "muted") + fmt_bytes(stats.get("log_size_bytes", 0))
        )
        lines.append("  " + truncate(act, max(10, width - 2)))
        backoff = int(stats.get("backoff_until", 0) or 0)
        if backoff > time.time():
            lines.append("  " + paint("⏸ auto-rotation backing off until " + fmt_ts(backoff), "yellow"))
        lines.append("")

        lines.append(_tui_section("QUICK ACTIONS", width, right="↑↓ select · Enter run"))
        items = self._overview_items(state)
        item_lines, mapping = self._render_items(items, "overview", width)
        base = len(lines)
        lines.extend(item_lines)
        return lines, [base + m for m in mapping]

    def _body_routing(self, state: dict, width: int) -> tuple[list[str], list[int]]:
        warp = state.get("warp") or {}
        egress = state.get("egress") or {}
        lane = state.get("lane") or {}
        probe = state.get("probe") or {}
        services = state.get("services") or {}

        lines: list[str] = []
        lines.append(_tui_section("ROUTING", width, right=f"local proxy :{services.get('proxy_port')}"))
        lines.extend(self._pair(
            width, "Mode", paint(mode_label(egress), "bold brightwhite"), "WARP", warp_phrase(warp),
        ))
        ip = warp.get("egress_v6") or warp.get("egress_ip") or ""
        if ip:
            ip_txt = paint(str(ip), "green")
        elif warp.get("checking_egress"):
            ip_txt = paint("checking…", "cyan")
        else:
            ip_txt = paint("not confirmed", "yellow")
        lines.extend(self._pair(width, "Egress IP", ip_txt, "Probe", probe_phrase(probe)))
        tor_txt = (
            (paint("● active", "green") if egress.get("tor_active") else paint("○ inactive", "muted"))
            + paint(" · " + str(egress.get("tor_target") or "not running"), "muted")
        )
        custom_txt = (
            paint(str(egress.get("custom_type") or "socks5") + " · ", "muted")
            + paint(str(egress.get("custom_current_node") or egress.get("custom_proxy") or "not set"), "brightwhite")
            + paint(f" · pool {int(egress.get('custom_pool_count') or 0)}", "muted")
        )
        lines.extend(self._pair(width, "Tor", tor_txt, "Custom", custom_txt))
        edge_txt = (
            paint(str(lane.get("edge_override") or "auto"), "brightwhite")
            + paint(" · pinned ", "muted") + str(lane.get("pinned_edge") or "none")
            + paint(f" · pool {len(lane.get('edge_pool') or [])}", "muted")
        )
        lines.extend(self._pair(
            width, "Edge", edge_txt, "Clean EPs", f"{len(egress.get('clean_endpoints') or [])} known",
        ))
        lines.append("")

        items = self._routing_items(state)
        item_lines, mapping = self._render_items(items, "routing", width)
        base = len(lines)
        lines.extend(item_lines)
        return lines, [base + m for m in mapping]

    def _body_protection(self, state: dict, width: int) -> tuple[list[str], list[int]]:
        services = state.get("services") or {}
        lane = state.get("lane") or {}
        repair = state.get("auto_repair") or {}

        lines: list[str] = []
        lines.append(_tui_section(
            "SAFETY SUMMARY", width,
            right=("administrator" if services.get("is_admin") else "standard user"),
        ))
        keeper = bool(services.get("keeper_running"))
        guard = bool(services.get("guard_running"))
        proxy_up = bool(services.get("proxy_listening"))
        autostart = bool(services.get("keeper_task") and services.get("guard_task"))
        firewall = bool(services.get("firewall_installed"))
        k_txt = (paint("● running", "green") if keeper else paint("○ stopped", "yellow")) + paint(" · " + _hb_text(services.get("keeper_heartbeat")), "muted")
        g_txt = (paint("● running", "green") if guard else paint("○ stopped", "yellow")) + paint(" · " + _hb_text(services.get("guard_heartbeat")), "muted")
        p_txt = (paint("● listening", "green") if proxy_up else paint("○ not listening", "yellow")) + paint(f" :{services.get('proxy_port')}", "muted")
        repair_txt = (paint("● on", "green") if repair.get("enabled", True) else paint("○ off", "muted")) + paint(f" · {repair.get('status') or 'idle'}", "muted")
        lines.extend(self._pair(width, "Keeper", k_txt, "Guard", g_txt))
        lines.extend(self._pair(
            width, "Local proxy", p_txt,
            "Auto-start", paint("● on", "green") if autostart else paint("○ off", "muted"),
        ))
        lines.extend(self._pair(
            width,
            "Auto-resume", paint("● on", "green") if services.get("auto_resume") else paint("○ off", "muted"),
            "Strict", paint("● on", "green") if lane.get("strict_mode") else paint("○ off", "muted"),
        ))
        lines.extend(self._pair(
            width,
            "Firewall", paint("● installed", "green") if firewall else paint("○ not installed", "muted"),
            "Auto-repair", repair_txt,
        ))
        lines.append("")

        items = self._protection_items(state)
        item_lines, mapping = self._render_items(items, "protection", width)
        base = len(lines)
        lines.extend(item_lines)
        return lines, [base + m for m in mapping]

    def _body_diagnostics(self, state: dict, width: int) -> tuple[list[str], list[int]]:
        health = state.get("health") or {}
        warp = state.get("warp") or {}
        lane = state.get("lane") or {}
        services = state.get("services") or {}

        lines: list[str] = []
        lines.append(_tui_section("HEALTH", width))
        lines.extend(health_lines(health, width, max_issues=12, detail=True))
        if not (health.get("issues") or []):
            lines.append("    " + paint("No problems detected — every check passed.", "green"))
        lines.append("")

        lines.append(_tui_section("ENVIRONMENT", width))
        env_rows = [
            ("OpenCode CLI", str(lane.get("cli_path") or "not found")),
            ("OpenCode Desktop", str(lane.get("desktop_path") or "not found")),
            ("WARP client", str(warp.get("bin") or "not found")),
            ("State folder", str(_state_dir())),
            ("Privileges", "administrator" if services.get("is_admin") else "standard user"),
        ]
        for label, value in env_rows:
            lines.append("  " + paint(pad(label, 17), "muted") + value)
        lines.append("")

        items = self._diagnostics_items(state)
        item_lines, mapping = self._render_items(items, "diagnostics", width)
        base = len(lines)
        lines.extend(item_lines)
        return lines, [base + m for m in mapping]

    def _body_setup(self, state: dict, width: int) -> tuple[list[str], list[int]]:
        boot = self.bootstrap or {}
        steps = boot.get("steps") or []
        ready_n = sum(1 for s in steps if s.get("state") == "ready")
        lines: list[str] = []
        right = f"{ready_n}/{len(steps)} ready" if steps else "checking…"
        if boot.get("onboarding_complete"):
            right += " · onboarding complete"
        lines.append(_tui_section("ONBOARDING", width, right=right))
        if not steps:
            lines.append("  " + paint("Reading setup state…", "muted"))
        for step in steps:
            ok = step.get("state") == "ready"
            mark = paint("✓", "bold green") if ok else paint("✗", "bold brightred")
            title = paint(pad(str(step.get("title") or step.get("id") or "?"), 22), "brightwhite")
            state_txt = paint(str(step.get("state") or ""), "green" if ok else "yellow")
            detail = paint(str(step.get("detail") or ""), "muted")
            lines.append(f"  {mark} {title} {state_txt}  {detail}")
            desc = str(step.get("description") or "")
            if desc:
                lines.append("      " + paint(desc, "faint"))
        lines.append("")

        items = self._setup_items(state)
        item_lines, mapping = self._render_items(items, "setup", width)
        base = len(lines)
        lines.extend(item_lines)
        return lines, [base + m for m in mapping]

    def _logs_data(self) -> tuple[str, Path, list[str]]:
        source = LOG_SOURCES[self.log_idx % len(LOG_SOURCES)]
        try:
            path = _log_paths()[source]
        except Exception:
            path = Path(f"{source}.log")
        return source, path, _tail_file(path, 2000)

    def _render_logs_body(self, width: int, body_h: int) -> list[str]:
        source, path, lines = self._logs_data()
        visible = max(0, body_h - 2)
        max_back = max(0, len(lines) - visible)
        if self.log_back > max_back:
            self.log_back = max_back
        self._logs_visible = max(1, visible)
        self._logs_max_back = max_back

        tabs: list[str] = []
        for i, src in enumerate(LOG_SOURCES):
            token = f" {i + 1} {src} "
            if src == source:
                tabs.append(paint(token, "bold brightwhite bg-tab") if _COLOR else f"[{i + 1} {src}]")
            else:
                tabs.append(paint(token, "muted"))
        left = " " + " ".join(tabs)
        if self.log_back > 0:
            right = paint(f"▲ {self.log_back} lines back ", "yellow")
        else:
            right = paint("● LIVE ", "green")
        gap = max(1, width - vlen(left) - vlen(right))
        head1 = truncate(left + " " * gap + right, width)
        if path.is_file():
            try:
                st = path.stat()
                size_txt = fmt_bytes(st.st_size)
                mtime_txt = fmt_ts(st.st_mtime)
            except Exception:
                size_txt, mtime_txt = "?", "?"
        else:
            size_txt, mtime_txt = "missing", "—"
        head2 = truncate(
            paint(f"  {path}", "faint") + paint(f"  · {size_txt} · updated {mtime_txt}", "faint"),
            width,
        )
        rows: list[str] = [head1, head2]
        if visible <= 0:
            return (rows + [""] * max(0, body_h - len(rows)))[:body_h]

        end = max(0, len(lines) - self.log_back)
        start = max(0, end - visible)
        window = lines[start:end]
        if not window:
            if not lines:
                rows.append("  " + paint("(no log lines yet — this log is written when the component runs)", "faint"))
            else:
                rows.append("  " + paint("(end of log)", "faint"))
        else:
            for line in window:
                clean = _strip_ansi(line)
                rows.append("  " + (paint(clean, _log_line_style(clean)) if _COLOR else clean))
        while len(rows) < body_h:
            rows.append("")
        return rows[:body_h]

    # -- footer ------------------------------------------------------------------

    def _status_line(self, width: int, busy: str, busy_started: float, toast: dict | None, state_err: str) -> str:
        if busy:
            spin = _SPINNER[int(time.time() * 10) % len(_SPINNER)]
            elapsed = max(0, int(time.time() - busy_started)) if busy_started else 0
            text = f" {spin} {busy}" + (f"  ({elapsed}s)" if elapsed >= 2 else "")
            return truncate(paint(text, "bold cyan"), width)
        if toast:
            ok = bool(toast.get("ok"))
            icon = "✓" if ok else "✗"
            tone = "bold green" if ok else "bold brightred"
            return truncate(" " + paint(f"{icon} {toast.get('text')}", tone), width)
        if state_err:
            return truncate(" " + paint("! " + state_err, "yellow"), width)
        return ""

    def _hints_line(self, width: int, state: dict) -> str:
        if self.page == "logs":
            text = " ↑↓ scroll · PgUp/PgDn page · ←→ / [ ] source (1-4) · End live · Tab page · q quit"
        else:
            text = " ↑↓ select · Enter run · Tab page · r refresh · h hop · f fix all · ? help · q quit"
        return truncate(paint(text, "faint"), width)

    # -- modals ------------------------------------------------------------------

    def _box(self, title: str, content_lines: list[str], footer: str, iw: int) -> list[str]:
        total = iw + 4
        title = truncate(str(title), max(4, iw - 6))
        top_prefix = f"╭─ {title} "
        top = top_prefix + "─" * max(0, total - len(top_prefix) - 1) + "╮"
        sep = "├" + "─" * (total - 2) + "┤"
        bottom = "╰" + "─" * (total - 2) + "╯"
        border = "bold brightcyan"
        out = [paint(top, border)]
        for line in content_lines:
            out.append(paint("│ ", border) + pad(line, iw) + paint(" │", border))
        if footer:
            out.append(paint(sep, border))
            out.append(paint("│ ", border) + pad(paint(str(footer), "muted"), iw) + paint(" │", border))
        out.append(paint(bottom, border))
        return out

    def _overlay(self, rows: list[str], box: list[str], width: int, height: int) -> list[str]:
        bw = max((vlen(b) for b in box), default=0)
        left = max(0, (width - bw) // 2)
        top = max(0, (height - len(box)) // 2)
        out = list(rows)
        for i, line in enumerate(box):
            r = top + i
            if 0 <= r < len(out):
                right_pad = max(0, width - left - vlen(line))
                out[r] = " " * left + line + " " * right_pad
        return out

    def _pager_metrics(self, modal: dict) -> tuple[list[str], int, int, int]:
        width, height = self._dims()
        iw = max(24, min(width - 10, 110))
        content_rows = max(3, height - 6)
        wrapped: list[str] = []
        for line in modal.get("lines") or []:
            wrapped.extend(_wrap_pre(str(line), iw))
        return wrapped, content_rows, iw, height

    def _apply_modal(self, rows: list[str], width: int, height: int) -> list[str]:
        modal = self.modal or {}
        kind = modal.get("kind")
        if kind == "prompt":
            label = str(modal.get("label") or "Input")
            value = str(modal.get("value") or "")
            iw = max(24, min(width - 10, 76))
            content = wrap_text(label, iw)
            max_val = max(8, iw - 4)
            shown = value if len(value) <= max_val else "…" + value[-(max_val - 1):]
            input_line = paint("▸ ", "cyan") + paint(shown, "bold brightwhite") + paint("█", "cyan")
            content = content + ["", input_line]
            box = self._box("Edit", content, "Enter save · Esc cancel · Ctrl+U clear", iw)
            return self._overlay(rows, box, width, height)
        if kind == "confirm":
            text = str(modal.get("text") or "")
            iw = max(24, min(width - 10, 76))
            content = wrap_text(text, iw)
            box = self._box("Confirm", content, "Y / Enter confirm · N / Esc cancel", iw)
            return self._overlay(rows, box, width, height)
        if kind in ("pager", "help"):
            wrapped, content_rows, iw, height = self._pager_metrics(modal)
            total = len(wrapped)
            max_scroll = max(0, total - content_rows)
            scroll = max(0, min(int(modal.get("scroll", 0) or 0), max_scroll))
            modal["scroll"] = scroll
            modal["_max_scroll"] = max_scroll
            modal["_page"] = content_rows
            view = wrapped[scroll:scroll + content_rows]
            while len(view) < content_rows:
                view.append("")
            title = str(modal.get("title") or "View")
            pos = f"{scroll + 1}-{min(total, scroll + content_rows)} of {total}" if total else "empty"
            box = self._box(
                f"{title}  ({pos})", view,
                "↑↓ scroll · PgUp/PgDn page · Home/End · Esc / Enter close", iw,
            )
            return self._overlay(rows, box, width, height)
        return rows

    # -- frame composition -------------------------------------------------------

    def _render_frame(self) -> list[str]:
        width, height = self._dims()
        self.width, self.height = width, height
        with self.lock:
            state = self.state if isinstance(self.state, dict) else {}
            state_err = self.state_err
            state_ts = self.state_ts
        health = state.get("health") or {}
        with self.action_lock:
            busy = self.busy
            busy_started = self.busy_started
        toast = self.toast
        now = time.time()
        if toast and float(toast.get("expires", 0) or 0) <= now:
            self.toast = None
            toast = None

        body_h = max(1, height - 5)

        if state_err and not state:
            body = [
                "",
                "  " + paint("Could not read state: " + state_err, "brightred"),
                "  " + paint("Run `VoidPT doctor` in a terminal for details.", "muted"),
            ]
            body_rows = (body + [""] * body_h)[:body_h]
        elif not state:
            dot = _SPINNER[int(now * 8) % len(_SPINNER)]
            body = ["", f"  {paint(dot, 'cyan')} {paint('Reading state…', 'muted')}"]
            body_rows = (body + [""] * body_h)[:body_h]
        elif self.page == "logs":
            body_rows = self._render_logs_body(width, body_h)
        else:
            builders = {
                "overview": self._body_overview,
                "routing": self._body_routing,
                "protection": self._body_protection,
                "diagnostics": self._body_diagnostics,
                "setup": self._body_setup,
            }
            builder = builders.get(self.page, self._body_overview)
            lines, mapping = builder(state, width)
            if state_err:
                lines = ["  " + paint("! " + state_err, "yellow")] + lines
                mapping = [m + 1 for m in mapping]
            sel = int(self.sel.get(self.page, 0) or 0)
            body_rows = self._window(lines, mapping, sel, body_h, self.page)

        top = self._top_bar(health, width, state_ts)
        tabs = self._tabs_bar(width, state)
        sep = paint("─" * width, "faint") if _COLOR else "-" * width
        status = self._status_line(width, busy, busy_started, toast, state_err)
        hints = self._hints_line(width, state)

        rows = [top, tabs, sep, *body_rows, status, hints]
        rows = [truncate(r, width) for r in rows]
        if len(rows) < height:
            rows.extend([""] * (height - len(rows)))
        rows = rows[:height]
        if self.modal:
            rows = self._apply_modal(rows, width, height)
            rows = [truncate(r, width) for r in rows]
            if len(rows) < height:
                rows.extend([""] * (height - len(rows)))
            rows = rows[:height]
        return rows

    def _paint_rows(self, rows: list[str]) -> None:
        parts: list[str] = []
        for i, row in enumerate(rows):
            parts.append(f"\x1b[{i + 1};1H")
            parts.append(row)
            parts.append("\x1b[0m\x1b[K")
        try:
            self.out.write("".join(parts))
            self.out.flush()
        except Exception:
            pass

    # -- key handling ------------------------------------------------------------

    def _go_page(self, page: str) -> None:
        if page not in PAGE_ORDER:
            return
        self.page = page
        if page == "setup":
            self.bootstrap_ts = 0.0

    def _set_log_source(self, idx: int) -> None:
        idx = idx % len(LOG_SOURCES)
        if idx != self.log_idx:
            self.log_idx = idx
            self.log_back = 0

    def _handle_key(self, key: str) -> None:
        if not key:
            return
        if self.modal:
            self._handle_modal_key(key)
            return
        if key == "ctrl-c":
            self.running = False
            return
        if self.page == "logs" and key in ("1", "2", "3", "4"):
            self._set_log_source(int(key) - 1)
            return
        if key in ("1", "2", "3", "4", "5", "6"):
            self._go_page(PAGE_ORDER[int(key) - 1])
            return
        if key == "tab":
            self._go_page(PAGE_ORDER[(PAGE_ORDER.index(self.page) + 1) % len(PAGE_ORDER)])
            return
        if key == "shift-tab":
            self._go_page(PAGE_ORDER[(PAGE_ORDER.index(self.page) - 1) % len(PAGE_ORDER)])
            return
        if key == "?":
            self._open_help()
            return
        if key in ("q", "Q"):
            self.running = False
            return
        if key == "esc":
            if self.page != "overview":
                self._go_page("overview")
            return
        if key in ("r", "ctrl-l"):
            self._do_refresh()
            return
        if key == "h":
            self._do_hop()
            return
        if key == "f":
            self._do_fix_all()
            return
        if self.page == "logs":
            self._handle_logs_key(key)
        else:
            self._handle_items_key(key)

    def _handle_items_key(self, key: str) -> None:
        items = self._items_for(self.page)
        n = len(items)
        if n == 0:
            return
        cur = max(0, min(int(self.sel.get(self.page, 0) or 0), n - 1))
        if key in ("up", "k"):
            self.sel[self.page] = max(0, cur - 1)
        elif key in ("down", "j"):
            self.sel[self.page] = min(n - 1, cur + 1)
        elif key == "home":
            self.sel[self.page] = 0
        elif key == "end":
            self.sel[self.page] = n - 1
        elif key in ("pgup", "pgdn"):
            step = max(1, (self.height - 8) // 2)
            delta = -step if key == "pgup" else step
            self.sel[self.page] = max(0, min(n - 1, cur + delta))
        elif key in ("enter", " "):
            item = items[cur]
            run = item.get("run")
            if callable(run):
                try:
                    run()
                except Exception as exc:
                    self._toast(False, f"{type(exc).__name__}: {exc}")

    def _handle_logs_key(self, key: str) -> None:
        visible = max(1, int(getattr(self, "_logs_visible", 10) or 10))
        max_back = int(getattr(self, "_logs_max_back", 0) or 0)
        if key in ("up", "k"):
            self.log_back = min(max_back, self.log_back + 1)
        elif key in ("down", "j"):
            self.log_back = max(0, self.log_back - 1)
        elif key == "pgup":
            self.log_back = min(max_back, self.log_back + max(1, visible - 1))
        elif key == "pgdn":
            self.log_back = max(0, self.log_back - max(1, visible - 1))
        elif key in ("home", "g"):
            self.log_back = max_back
        elif key in ("end", "G"):
            self.log_back = 0
        elif key in ("left", "["):
            self._set_log_source(self.log_idx - 1)
        elif key in ("right", "]", "s", "enter"):
            self._set_log_source(self.log_idx + 1)

    def _handle_modal_key(self, key: str) -> None:
        modal = self.modal
        if not modal:
            return
        kind = modal.get("kind")
        if kind == "prompt":
            if key == "esc":
                self.modal = None
                return
            if key == "enter":
                cb = modal.get("on_submit")
                value = str(modal.get("value") or "")
                self.modal = None
                if callable(cb):
                    try:
                        cb(value)
                    except Exception as exc:
                        self._toast(False, f"{type(exc).__name__}: {exc}")
                return
            if key == "backspace":
                modal["value"] = str(modal.get("value") or "")[:-1]
                return
            if key == "ctrl-u":
                modal["value"] = ""
                return
            if key in ("ctrl-c",):
                self.modal = None
                return
            if len(key) == 1 and key.isprintable():
                modal["value"] = str(modal.get("value") or "") + key
            return
        if kind == "confirm":
            if key in ("y", "Y", "enter"):
                cb = modal.get("on_yes")
                self.modal = None
                if callable(cb):
                    try:
                        cb()
                    except Exception as exc:
                        self._toast(False, f"{type(exc).__name__}: {exc}")
                return
            if key in ("n", "N", "esc", "ctrl-c", "q", "Q"):
                self.modal = None
                return
            return
        if kind in ("pager", "help"):
            max_scroll = int(modal.get("_max_scroll", 0) or 0)
            page = max(1, int(modal.get("_page", 10) or 10))
            cur = int(modal.get("scroll", 0) or 0)
            if key in ("esc", "enter", "q", "Q", "ctrl-c", "?"):
                self.modal = None
                return
            if key in ("up", "k"):
                modal["scroll"] = max(0, cur - 1)
            elif key in ("down", "j"):
                modal["scroll"] = min(max_scroll, cur + 1)
            elif key == "pgup":
                modal["scroll"] = max(0, cur - page)
            elif key == "pgdn":
                modal["scroll"] = min(max_scroll, cur + page)
            elif key in ("home", "g"):
                modal["scroll"] = 0
            elif key in ("end", "G"):
                modal["scroll"] = max_scroll
            return
        if key in ("esc", "ctrl-c"):
            self.modal = None

    # -- main loop ---------------------------------------------------------------

    def run(self) -> int:
        width, height = self._dims()
        self.width, self.height = width, height
        self.running = True
        _enable_windows_vt()
        reader = None
        out = self.out
        try:
            reader = KeyReader()
            out.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")
            out.flush()
            poll = threading.Thread(target=self._poll_state, daemon=True, name="ouc-cli-poll")
            poll.start()
            last_draw = 0.0
            dirty = True
            while self.running:
                now = time.time()
                size = self._dims()
                if size != (self.width, self.height):
                    self.width, self.height = size
                    dirty = True
                if dirty or (now - last_draw) >= 0.2:
                    rows = self._render_frame()
                    self._paint_rows(rows)
                    last_draw = now
                    dirty = False
                key = reader.read(0.05)
                if key:
                    self._handle_key(key)
                    dirty = True
        finally:
            self.stop_event.set()
            self.wake.set()
            if reader is not None:
                try:
                    reader.close()
                except Exception:
                    pass
            try:
                out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
                out.flush()
            except Exception:
                pass
        return 0


def _wrap_pre(line: str, width: int) -> list[str]:
    line = str(line).rstrip("\r\n")
    if len(line) <= width:
        return [line]
    stripped = line.lstrip(" ")
    lead = line[: len(line) - len(stripped)]
    if len(lead) >= width - 8:
        lead = ""
        stripped = line
    parts = wrap_text(stripped, max(8, width - len(lead)))
    return [lead + p for p in parts] if parts else [line[:width]]


_HELP_LINES = [
    "  NAVIGATION",
    "    Tab / Shift+Tab    next / previous page",
    "    1 … 6              jump straight to a page (on Logs: 1-4 pick the log source)",
    "    ↑ ↓ / k j          move selection (Logs: scroll one line)",
    "    PgUp PgDn          page up / down",
    "    Home End / g G     first / last item (Logs: g oldest · G live tail)",
    "    Enter / Space      run the highlighted action",
    "    r                  refresh state now",
    "    Esc                close a dialog / return to Overview",
    "    q  (or Ctrl+C)     quit the dashboard",
    "",
    "  QUICK KEYS",
    "    h                  rotate egress identity now (hop)",
    "    f                  fix everything (run every recommended fix)",
    "    ?                  open this help",
    "",
    "  PAGES",
    "    Overview           health summary, connection, protection, quick actions",
    "    Routing            egress modes, WARP scope, Tor, custom proxy, edge, clean endpoints",
    "    Protection         workers, toggles, maintenance and danger-zone actions",
    "    Diagnostics        every health issue with one-click fixes, doctor, environment",
    "    Logs               guard / keeper / opencode / proxy tails (←→ switches, End = live)",
    "    Setup              onboarding steps, install / repair, launch OpenCode, about",
    "",
    "  SUBCOMMANDS (for scripts and terminals)",
    "    VoidPT status [--json] [--wait SEC]",
    "    VoidPT watch [-i SEC]",
    "    VoidPT hop | mode <warp|tor|custom|clean> | scope <tun|isolated>",
    "    VoidPT fix [action] | worker <keeper|guard> <on|off> | workers-restart",
    "    VoidPT warp <status|connect|disconnect|repair>",
    "    VoidPT tor <status|on|off|rotate> | proxy <status|rotate|set ADDR>",
    "    VoidPT endpoint <list|test|apply EP|reset|heal>",
    "    VoidPT edge <status|reroll|pin EDGE|pool>",
    "    VoidPT autostart|firewall|strict|auto-resume|auto-repair|desktop-proxy <on|off>",
    "    VoidPT launch desktop|cli | background [start|stop|status|run]",
    "    VoidPT setup [step] | install | uninstall -y | deep-reset -y | clear-blacklist",
    "    VoidPT logs [source] [-n N] [-f] | doctor | about | version",
    "    Run `VoidPT <command> --help` for details.",
]


_HELP_EPILOG = """\
examples:
  VoidPT                       open the interactive terminal dashboard
  VoidPT status                print health, routing and protection report
  VoidPT status --json         machine-readable full state
  VoidPT watch -i 2            live plain-text status (no full screen)
  VoidPT hop                   rotate the egress identity right now
  VoidPT background            start the headless auto-repair daemon (CLI/TUI only)
  VoidPT background status     show daemon PID, heartbeat and repair state
  VoidPT background stop       stop the background daemon
  VoidPT fix                   run every recommended one-click fix
  VoidPT fix connect_warp      run one specific fix
  VoidPT mode tor              switch egress mode (warp|tor|custom|clean)
  VoidPT mode custom --proxy 127.0.0.1:7890 --type http
  VoidPT endpoint test         benchmark clean Cloudflare endpoints
  VoidPT logs proxy -f         follow the proxy log
  VoidPT setup                 run every onboarding step
  VoidPT doctor                run the health check
"""


def _add_common(parser: argparse.ArgumentParser, suppress: bool) -> None:
    kw = {"default": argparse.SUPPRESS} if suppress else {"default": False}
    parser.add_argument("--json", action="store_true", help="print the raw JSON result", **kw)
    parser.add_argument("--no-color", action="store_true", help="disable colored output", **kw)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="VoidPT",
        description=f"{APP_NAME} v{APP_VERSION} — terminal control center (CLI + TUI).",
        epilog=_HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(parser, suppress=False)
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    def add(name: str, help_text: str, func, needs_api: bool = True, aliases: tuple[str, ...] = ()):
        sp = sub.add_parser(name, aliases=list(aliases), help=help_text, description=help_text)
        _add_common(sp, suppress=True)
        sp.set_defaults(func=func, needs_api=needs_api)
        return sp

    # -- interactive / viewing -------------------------------------------------
    sp = add("tui", "open the interactive full-screen dashboard", cmd_tui)
    sp.add_argument("--refresh", type=float, default=2.5, metavar="SEC", help="state refresh interval (default 2.5)")
    sp.add_argument("--page", choices=PAGE_ORDER, default="overview", help="starting page")

    sp = add("status", "show health, routing and protection report", cmd_status)
    sp.add_argument("--wait", type=float, default=2.5, metavar="SEC", help="max seconds to wait for fresh egress/probe checks")

    sp = add("watch", "live plain-text status report", cmd_watch)
    sp.add_argument("-i", "--interval", type=float, default=2.0, metavar="SEC", help="refresh interval (default 2.0)")

    # -- rotation / routing ----------------------------------------------------
    add("hop", "rotate the egress identity now (WARP /64, Tor circuit or proxy node)", cmd_hop, aliases=("rotate",))

    sp = add("mode", "switch the active egress mode", cmd_mode)
    sp.add_argument("mode", choices=["warp", "tor", "custom", "clean"], help="egress mode to activate")
    sp.add_argument("--proxy", metavar="ADDR", help="custom proxy address or pool (host:port[,host:port...])")
    sp.add_argument("--type", choices=["socks5", "http"], help="custom proxy protocol (default: keep current)")

    sp = add("scope", "set the WARP scope", cmd_scope)
    sp.add_argument("scope", choices=["tun", "isolated"], help="tun = full system, isolated = app-only proxy")

    sp = add("warp", "control Cloudflare WARP", cmd_warp)
    sp.add_argument("action", nargs="?", default="status", choices=["status", "connect", "disconnect", "repair"])

    sp = add("tor", "control the Tor egress", cmd_tor)
    sp.add_argument("action", nargs="?", default="status", choices=["status", "on", "off", "rotate"])

    sp = add("proxy", "manage the custom proxy pool", cmd_proxy)
    psub = sp.add_subparsers(dest="action", metavar="<action>", required=True)
    psub.add_parser("status", help="show the custom proxy configuration").set_defaults(func=cmd_proxy, needs_api=True)
    psub.add_parser("rotate", help="switch to the next working node").set_defaults(func=cmd_proxy, needs_api=True)
    pset = psub.add_parser("set", help="configure a custom proxy and switch to custom mode")
    pset.add_argument("address", help="host:port or a pool separated by commas/semicolons/newlines")
    pset.add_argument("--type", choices=["socks5", "http"], default="socks5")
    pset.set_defaults(func=cmd_proxy, needs_api=True)

    sp = add("endpoint", "manage clean Cloudflare WireGuard endpoints", cmd_endpoint)
    esub = sp.add_subparsers(dest="action", metavar="<action>", required=True)
    esub.add_parser("list", help="list the known clean endpoints").set_defaults(func=cmd_endpoint, needs_api=True)
    etest = esub.add_parser("test", help="benchmark endpoints with ping")
    etest.add_argument("--timeout", type=float, default=1.2, metavar="SEC")
    etest.set_defaults(func=cmd_endpoint, needs_api=True)
    eapply = esub.add_parser("apply", help="apply a specific endpoint (ip:port)")
    eapply.add_argument("endpoint")
    eapply.set_defaults(func=cmd_endpoint, needs_api=True)
    esub.add_parser("reset", help="reset WARP to the default endpoint").set_defaults(func=cmd_endpoint, needs_api=True)
    esub.add_parser("heal", help="benchmark and apply the fastest responsive endpoint").set_defaults(func=cmd_endpoint, needs_api=True)

    sp = add("edge", "Cloudflare edge pool controls", cmd_edge)
    egsub = sp.add_subparsers(dest="action", metavar="<action>", required=True)
    egsub.add_parser("status", help="show pinned edge, override and pool size").set_defaults(func=cmd_edge, needs_api=True)
    egsub.add_parser("reroll", help="re-roll to a fresh Cloudflare edge").set_defaults(func=cmd_edge, needs_api=True)
    egpin = egsub.add_parser("pin", help="pin an edge IP address, or pass 'auto'")
    egpin.add_argument("edge")
    egpin.set_defaults(func=cmd_edge, needs_api=True)
    egsub.add_parser("pool", help="refresh the live opencode.ai IPv6 edge pool").set_defaults(func=cmd_edge, needs_api=True)

    # -- repair / protection ---------------------------------------------------
    sp = add("fix", "run every recommended fix, or one specific fix", cmd_fix)
    sp.add_argument("action", nargs="?", help="fix id (e.g. start_keeper, restart_workers, connect_warp, repair_warp, hop, fix_port, start_tor, connect_opencode, install)")

    sp = add("worker", "start or stop a background worker", cmd_worker)
    sp.add_argument("name", choices=["keeper", "guard"])
    sp.add_argument("state", choices=["on", "off"], metavar="on|off")

    add("workers-restart", "restart the keeper and guard workers", cmd_workers_restart)

    onoff = [
        ("autostart", "toggle logon auto-start tasks", lambda a, e: a.toggle_autostart(e)),
        ("firewall", "toggle the Windows Firewall kill-switch (may prompt UAC)", lambda a, e: a.toggle_firewall(e)),
        ("strict", "toggle strict fail-closed mode", lambda a, e: a.toggle_strict_mode(e)),
        ("auto-resume", "toggle auto-resume after rotation", lambda a, e: a.toggle_auto_resume(e)),
        ("auto-repair", "toggle automatic connection repair", lambda a, e: a.toggle_auto_repair(e)),
        ("desktop-proxy", "wire or unwire the OpenCode Desktop service proxy", lambda a, e: a.toggle_desktop_service_proxy(e)),
    ]
    for cname, chelp, method in onoff:
        sp = add(cname, chelp, (lambda m: (lambda api, ns: _print_result(m(api, ns.state == "on"), ns.json)))(method))
        sp.add_argument("state", choices=["on", "off"], metavar="on|off")

    # -- maintenance / setup ---------------------------------------------------
    sp = add("service", "manage the OpenCode background service", cmd_service)
    ssub = sp.add_subparsers(dest="action", metavar="<action>", required=True)
    ssub.add_parser("restart", help="restart the OpenCode service and re-wire its proxy").set_defaults(func=cmd_service, needs_api=True)

    sp = add("launch", "launch OpenCode through the local proxy lane", cmd_launch)
    sp.add_argument("target", choices=["desktop", "cli"])

    sp = add(
        "background",
        "run the headless auto-repair daemon (CLI/TUI only, no GUI/web)",
        cmd_background,
        needs_api=False,
    )
    sp.add_argument(
        "action",
        nargs="?",
        default="start",
        choices=["start", "stop", "status", "run"],
        help="start (default), stop, status, or run in the foreground",
    )

    sp = add("deep-reset", "clear caches and client lockouts, then rotate identity", cmd_deep_reset)
    sp.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")

    add("clear-blacklist", "clear the rotated /64 blacklist", cmd_clear_blacklist)

    sp = add("setup", "install and configure missing components", cmd_setup)
    sp.add_argument("step", nargs="?", default="all", choices=["all", "core", "opencode", "warp", "configure"],
                    help="setup step to run (default: all)")

    add("install", "install or repair shims, PATH, tasks, WARP and proxy", cmd_install, aliases=("repair",))

    sp = add("uninstall", "remove tasks, shims, proxy overrides and local state", cmd_uninstall)
    sp.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")

    # -- logs / diagnostics / info --------------------------------------------
    sp = add("logs", "show or follow log files", cmd_logs, needs_api=False)
    sp.add_argument("source", nargs="?", default="all", help="guard, keeper, opencode, proxy (default: all)")
    sp.add_argument("-n", "--lines", type=int, default=0, metavar="N", help="number of lines (default: 10 all / 40 single)")
    sp.add_argument("-f", "--follow", action="store_true", help="follow a single log file live")

    add("doctor", "run the full WARP/keeper/guard/shim doctor check", cmd_doctor, needs_api=False)

    sp = add("about", "about, credits and quick command reference", cmd_about)
    sp = add("version", "print the version", cmd_version, needs_api=False)

    # Allow --json / --no-color after nested actions too (e.g. `endpoint test --json`).
    for group in (psub, esub, egsub, ssub):
        nested = getattr(group, "_name_parser_map", None) or getattr(group, "choices", {}) or {}
        for nested_parser in nested.values():
            _add_common(nested_parser, suppress=True)
    return parser


def _dispatch(ns) -> int:
    func = getattr(ns, "func", None)
    if func is None:
        return -1
    api = _make_api() if getattr(ns, "needs_api", True) else None
    try:
        return int(func(api, ns) or 0)
    except KeyboardInterrupt:
        print()
        return 130
    except Exception as exc:
        if getattr(ns, "json", False):
            print(json.dumps({"ok": False, "message": f"{type(exc).__name__}: {exc}"}))
        else:
            print(f"{paint('[FAIL]', 'bold brightred')} {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not _ensure_stdio():
        return 2
    for stream in (sys.stdout, sys.stderr):
        try:
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:
            pass

    parser = build_parser()
    ns = parser.parse_args(argv)
    configure_color(bool(getattr(ns, "no_color", False)))
    if getattr(ns, "command", None) is None:
        if sys.stdin is not None and sys.stdin.isatty() and sys.stdout.isatty() and not getattr(ns, "json", False):
            ns_tui = parser.parse_args(["tui", *argv])
            return _dispatch(ns_tui)
        ns_stat = parser.parse_args(["status", *argv])
        return _dispatch(ns_stat)
    return _dispatch(ns)


if __name__ == "__main__":
    raise SystemExit(main())
