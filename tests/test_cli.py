"""Tests for the terminal control center (CLI + TUI) in src/ouc_cli.py."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import ouc_cli

_NOARG_ACTIONS = (
    "hop_now",
    "fix_everything",
    "install_or_repair",
    "uninstall_all",
    "repair_warp_connection",
    "fix_opencode_service",
    "deep_reset_identity",
    "launch_desktop",
    "launch_cli",
    "clear_blacklist",
    "reroll_edge",
    "refresh_edge_pool",
    "reset_clean_endpoint",
    "auto_heal_endpoint",
    "warp_connect",
    "warp_disconnect",
    "rotate_tor_circuit",
    "rotate_custom_proxy",
    "restart_workers",
)


def make_state() -> dict:
    now = int(time.time())
    return {
        "warp": {
            "installed": True,
            "bin": r"C:\Program Files\Cloudflare\Cloudflare WARP\warp-cli.EXE",
            "connected": True,
            "mode": "warp",
            "egress_mode": "warp",
            "status_text": "Connected",
            "adapter_v6": "2606:4700:110:86a5::1",
            "egress_v6": "2606:4700:103:3a0e::278:cb",
            "egress_ip": "2606:4700:103:3a0e::278:cb",
            "egress_prefix": "2606:4700:103:3a0e::/64",
            "is_cf": True,
            "checking_egress": False,
            "rotating": False,
        },
        "services": {
            "keeper_running": True,
            "guard_running": True,
            "keeper_task": True,
            "guard_task": True,
            "proxy_listening": True,
            "proxy_port": 41987,
            "firewall_installed": False,
            "is_admin": False,
            "auto_resume": True,
            "keeper_heartbeat": 12.0,
            "guard_heartbeat": 5.0,
        },
        "lane": {
            "pinned_edge": "2606:4700:10::6814:2211",
            "edge_override": "auto",
            "edge_pool": ["2606:4700:10::1", "2606:4700:10::2"],
            "strict_mode": False,
            "cli_path": r"C:\Users\tester\AppData\Roaming\npm\opencode.cmd",
            "desktop_path": "",
            "path_wired": True,
            "desktop_service_wired": True,
            "scripts_installed": True,
        },
        "stats": {
            "hops": 12,
            "blacklist_count": 2,
            "blacklist": ["2606:4700:1::/64", "2606:4700:2::/64"],
            "last_hop": now - 120,
            "failed_hops": 1,
            "backoff_until": 0,
            "db": {"projects": 3, "sessions": 5, "messages": 42},
            "log_size_bytes": 2048,
        },
        "logs": {"guard": [], "keeper": [], "opencode": [], "proxy": []},
        "egress": {
            "mode": "warp",
            "warp_scope": "tun",
            "custom_proxy": "",
            "custom_type": "socks5",
            "custom_pool_count": 0,
            "custom_current_node": "",
            "tor_active": False,
            "tor_target": "127.0.0.1:9050",
            "tor_running": False,
            "clean_endpoints": ["162.159.192.1:2408", "162.159.193.1:2408"],
        },
        "proxy": {
            "fallback_active": False,
            "fallback_age": 0,
            "errors_5m": 0,
            "fallbacks_5m": 0,
            "stream_resets_5m": 0,
            "active_connections": 1,
            "total_requests": 500,
            "last_event": "",
        },
        "auto_repair": {
            "enabled": True,
            "status": "idle",
            "actions": [],
            "max_per_hour": 6,
        },
        "probe": {"ok": True, "code": "ok", "ms": 120, "ts": now, "checking": False},
        "health": {
            "status": "bad",
            "title": "OpenCode needs attention",
            "sub": "Fix the problem below and OpenCode will work again.",
            "issues": [
                {
                    "level": "warn",
                    "title": "Auto-rotation is off",
                    "detail": "Zen Guard isn't running.",
                    "fix": "start_guard",
                    "fix_label": "Turn on",
                },
                {
                    "level": "bad",
                    "title": "WARP is disconnected",
                    "detail": "Traffic can't go through Cloudflare right now.",
                    "fix": "connect_warp",
                    "fix_label": "Connect",
                },
            ],
        },
    }


class FakeApi:
    """Strict stand-in for AvatarControlApi: unknown backend names raise AttributeError."""

    def __init__(self, state: dict | None = None) -> None:
        self.state = state if state is not None else make_state()
        self.state_error: str | None = None
        self.calls: list[tuple] = []
        self.results: dict = {}
        self.bootstrap = {
            "onboarding_complete": True,
            "ready": False,
            "needs_setup": True,
            "environment": {},
            "steps": [
                {
                    "id": "core",
                    "title": "Desktop runtime",
                    "description": "Background workers, command shims and the local proxy lane",
                    "state": "ready",
                    "required": True,
                    "detail": "Bundled and deployed",
                },
                {
                    "id": "opencode",
                    "title": "OpenCode",
                    "description": "Desktop app and command line tools",
                    "state": "ready",
                    "required": True,
                    "detail": "opencode.cmd",
                },
                {
                    "id": "warp",
                    "title": "Cloudflare WARP",
                    "description": "IPv6 /64 egress rotation provider",
                    "state": "missing",
                    "required": True,
                    "detail": "Not detected",
                },
                {
                    "id": "configure",
                    "title": "Protection services",
                    "description": "Keeper, Zen Guard and automatic resume at logon",
                    "state": "missing",
                    "required": True,
                    "detail": "Needs scheduled tasks and PATH wiring",
                },
            ],
            "version": "4.0.0",
            "install_dir": str(Path(tempfile.gettempdir()) / "VoidPT"),
        }
        for name in _NOARG_ACTIONS:
            setattr(self, name, (lambda n: (lambda *args: self._rec(n, *args)))(name))

    def _rec(self, name: str, *args):
        self.calls.append((name,) + args)
        override = self.results.get(name)
        if callable(override):
            return override(*args)
        if isinstance(override, dict):
            return copy.deepcopy(override)
        return {"ok": True, "message": f"{name} ok"}

    def get_state(self, force_egress: bool = False) -> dict:
        self.calls.append(("get_state", force_egress))
        if self.state_error:
            raise RuntimeError(self.state_error)
        return copy.deepcopy(self.state)

    def get_bootstrap_state(self) -> dict:
        return copy.deepcopy(self.bootstrap)

    def get_app_meta(self) -> dict:
        return {
            "name": "VoidPT",
            "version": "4.0.0",
            "author": "limoonsdev",
            "author_url": "https://github.com/limoonsdev",
            "credits": "UI, packaging and desktop shell by limoonsdev. Original Opencode Unlimited "
            "architecture by Avatar (ShadowySphinX).",
            "credits_url": "https://github.com/ShadowySphinX",
            "license": "MIT",
            "tagline": "Unlimited sessions. Zero friction.",
        }

    def _get_egress_state(self) -> dict:
        return copy.deepcopy(self.state.get("egress") or {})

    def set_egress_mode(self, mode: str, custom_proxy=None, custom_type=None):
        if custom_proxy is None:
            return self._rec("set_egress_mode", mode)
        return self._rec("set_egress_mode", mode, custom_proxy, custom_type)

    def set_warp_scope(self, scope: str):
        return self._rec("set_warp_scope", scope)

    def toggle_worker(self, name: str, enable: bool):
        return self._rec("toggle_worker", name, enable)

    def toggle_autostart(self, enable: bool):
        return self._rec("toggle_autostart", enable)

    def toggle_firewall(self, enable: bool):
        return self._rec("toggle_firewall", enable)

    def toggle_strict_mode(self, enable: bool):
        return self._rec("toggle_strict_mode", enable)

    def toggle_auto_resume(self, enable: bool):
        return self._rec("toggle_auto_resume", enable)

    def toggle_auto_repair(self, enable: bool):
        return self._rec("toggle_auto_repair", enable)

    def toggle_desktop_service_proxy(self, enable: bool):
        return self._rec("toggle_desktop_service_proxy", enable)

    def fix_issue(self, action: str):
        return self._rec("fix_issue", action)

    def set_edge_override(self, edge: str):
        return self._rec("set_edge_override", edge)

    def test_clean_endpoints(self, timeout: float = 1.2):
        return self._rec("test_clean_endpoints", timeout)

    def set_clean_endpoint(self, endpoint: str):
        return self._rec("set_clean_endpoint", endpoint)

    def toggle_tor_service(self, enable: bool):
        return self._rec("toggle_tor_service", enable)

    def bootstrap_run_step(self, step: str = "all"):
        return self._rec("bootstrap_run_step", step)


class CliTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.api = FakeApi()
        patcher = mock.patch.object(ouc_cli, "_make_api", return_value=self.api)
        self.addCleanup(patcher.stop)
        patcher.start()
        ouc_cli._COLOR = False
        self.addCleanup(setattr, ouc_cli, "_COLOR", False)

        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)
        (self.tmpdir / "logs").mkdir()
        self.log_paths = {
            "guard": self.tmpdir / "logs" / "guard.log",
            "keeper": self.tmpdir / "logs" / "keeper.log",
            "opencode": self.tmpdir / "logs" / "opencode.log",
            "proxy": self.tmpdir / "logs" / "proxy.log",
        }
        log_patcher = mock.patch.object(ouc_cli, "_log_paths", side_effect=lambda: dict(self.log_paths))
        self.addCleanup(log_patcher.stop)
        log_patcher.start()

    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = ouc_cli.main(argv)
        return int(rc), out.getvalue(), err.getvalue()

    def wait_until(self, predicate, timeout: float = 3.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def make_app(self, width: int = 100, height: int = 30, color: bool = True):
        ouc_cli._COLOR = color
        app = ouc_cli.TuiApp(self.api, refresh=2.5)
        app.width, app.height = width, height
        app._dims = lambda: (width, height)  # type: ignore[method-assign]
        app.state = self.api.get_state()
        app.state_ts = time.time()
        app.bootstrap = self.api.get_bootstrap_state()
        app.bootstrap_ts = time.time()
        app.running = True
        return app

    def render_text(self, app) -> str:
        rows = app._render_frame()
        return "\n".join(ouc_cli._strip_ansi(r) for r in rows)


# ---------------------------------------------------------------------------
# status / report tests
# ---------------------------------------------------------------------------


class StatusReportTests(CliTestBase):
    def test_status_report_lists_every_section(self) -> None:
        text = "\n".join(ouc_cli._strip_ansi(line) for line in ouc_cli.status_report(make_state()))
        for needle in (
            "VoidPT v4.0.0",
            "OpenCode needs attention",
            "fix: VoidPT fix connect_warp",
            "CONNECTION",
            "Cloudflare WARP · Full System TUN",
            "2606:4700:103:3a0e::278:cb",
            "PROTECTION",
            "WARP Keeper",
            "Zen Guard",
            "127.0.0.1:41987",
            "ROTATION & EDGE",
            "12 hops",
            "ROUTING FACTS",
            "2 known WireGuard Anycast endpoints",
            "ENVIRONMENT",
            "opencode.cmd",
            "standard user",
        ):
            self.assertIn(needle, text)

    def test_status_colored_output_contains_ansi_codes(self) -> None:
        ouc_cli._COLOR = True
        try:
            rendered = "\n".join(ouc_cli.status_report(make_state()))
        finally:
            ouc_cli._COLOR = False
        self.assertIn("\x1b[", rendered)
        self.assertEqual(ouc_cli._strip_ansi(rendered).count("CONNECTION"), 1)

    def test_status_command_text_and_json(self) -> None:
        rc, out, _ = self.run_cli(["status", "--no-color"])
        self.assertEqual(rc, 1)  # health.status == "bad"
        self.assertIn("OpenCode needs attention", out)
        self.assertIn("fix: VoidPT fix connect_warp", out)
        self.assertNotIn("\x1b[", out)
        self.assertIn(("get_state", True), self.api.calls)

        rc, out, _ = self.run_cli(["status", "--json"])
        self.assertEqual(rc, 1)
        data = json.loads(out)
        self.assertEqual(data["warp"]["connected"], True)
        self.assertEqual(data["egress"]["mode"], "warp")
        self.assertEqual(data["health"]["issues"][1]["fix"], "connect_warp")

    def test_status_returns_zero_when_healthy(self) -> None:
        self.api.state["health"] = {"status": "ok", "title": "Everything is working", "sub": "All good.", "issues": []}
        rc, out, _ = self.run_cli(["status", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("Everything is working", out)
        rc, _, _ = self.run_cli(["status", "--json"])
        self.assertEqual(rc, 0)

    def test_status_waits_while_checks_are_pending(self) -> None:
        calls = {"n": 0}
        pending = make_state()
        pending["warp"]["checking_egress"] = True

        def fake_get_state(force_egress: bool = False):
            calls["n"] += 1
            if calls["n"] == 2:
                pending["warp"]["checking_egress"] = False
                pending["warp"]["egress_v6"] = "2606:4700:103::beef"
                pending["health"] = {"status": "ok", "title": "Everything is working", "sub": "All good.", "issues": []}
            return copy.deepcopy(pending)

        with mock.patch.object(self.api, "get_state", side_effect=fake_get_state):
            rc, out, _ = self.run_cli(["status", "--no-color", "--wait", "1"])
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(calls["n"], 2)
        self.assertIn("2606:4700:103::beef", out)

    def test_watch_prints_report_until_interrupted(self) -> None:
        with mock.patch.object(ouc_cli.time, "sleep", side_effect=KeyboardInterrupt):
            rc, out, _ = self.run_cli(["watch", "--no-color", "-i", "1"])
        self.assertEqual(rc, 0)
        self.assertIn("OpenCode needs attention", out)
        self.assertIn("updated", out)

    def test_default_command_runs_status_when_not_a_tty(self) -> None:
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            rc, out, _ = self.run_cli(["--no-color"])
            self.assertEqual(rc, 1)
            self.assertIn("CONNECTION", out)
            rc, out, _ = self.run_cli(["--json"])
            self.assertEqual(rc, 1)
            self.assertTrue(json.loads(out)["health"]["issues"])

    def test_tui_refuses_without_terminal(self) -> None:
        rc, out, err = self.run_cli(["tui"])
        self.assertEqual(rc, 2)
        self.assertIn("needs a terminal", err)
        self.assertIn("status", err)


# ---------------------------------------------------------------------------
# subcommand tests
# ---------------------------------------------------------------------------


class SubcommandTests(CliTestBase):
    def test_hop_and_fix(self) -> None:
        rc, out, _ = self.run_cli(["hop", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("[ OK ] hop_now ok", out)
        self.assertIn(("hop_now",), self.api.calls)

        rc, out, _ = self.run_cli(["rotate", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["ok"], True)
        self.assertEqual(sum(1 for c in self.api.calls if c[0] == "hop_now"), 2)

        self.api.calls.clear()
        rc, _, _ = self.run_cli(["fix", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn(("fix_everything",), self.api.calls)

        rc, _, _ = self.run_cli(["fix", "connect_warp", "--json"])
        self.assertEqual(rc, 0)
        self.assertIn(("fix_issue", "connect_warp"), self.api.calls)

        self.api.results["fix_everything"] = {"ok": False, "message": "Nothing to fix."}
        rc, out, _ = self.run_cli(["fix", "--no-color"])
        self.assertEqual(rc, 1)
        self.assertIn("[FAIL] Nothing to fix.", out)

    def test_mode_custom_and_plain_modes(self) -> None:
        rc, _, _ = self.run_cli(["mode", "custom", "--proxy", "127.0.0.1:7890,10.0.0.2:1080", "--type", "http"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_egress_mode", "custom", "127.0.0.1:7890,10.0.0.2:1080", "http"), self.api.calls)

        self.api.calls.clear()
        self.api.state["egress"].update({"custom_proxy": "127.0.0.1:10808", "custom_type": "socks5"})
        rc, _, _ = self.run_cli(["mode", "custom"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_egress_mode", "custom", "127.0.0.1:10808", "socks5"), self.api.calls)

        self.api.calls.clear()
        rc, _, _ = self.run_cli(["mode", "tor", "--json"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_egress_mode", "tor"), self.api.calls)

        self.api.calls.clear()
        rc, _, _ = self.run_cli(["scope", "isolated"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_warp_scope", "isolated"), self.api.calls)

    def test_toggle_commands(self) -> None:
        cases = [
            ("autostart", "on", "toggle_autostart", True),
            ("autostart", "off", "toggle_autostart", False),
            ("firewall", "on", "toggle_firewall", True),
            ("firewall", "off", "toggle_firewall", False),
            ("strict", "on", "toggle_strict_mode", True),
            ("auto-resume", "off", "toggle_auto_resume", False),
            ("auto-repair", "on", "toggle_auto_repair", True),
            ("desktop-proxy", "off", "toggle_desktop_service_proxy", False),
        ]
        for cmd, state, method, expected in cases:
            with self.subTest(cmd=cmd, state=state):
                self.api.calls.clear()
                rc, out, _ = self.run_cli([cmd, state, "--no-color"])
                self.assertEqual(rc, 0, out)
                self.assertIn((method, expected), self.api.calls)

    def test_worker_commands(self) -> None:
        rc, _, _ = self.run_cli(["worker", "keeper", "off"])
        self.assertEqual(rc, 0)
        rc, _, _ = self.run_cli(["worker", "guard", "on"])
        self.assertEqual(rc, 0)
        rc, _, _ = self.run_cli(["workers-restart"])
        self.assertEqual(rc, 0)
        self.assertIn(("toggle_worker", "keeper", False), self.api.calls)
        self.assertIn(("toggle_worker", "guard", True), self.api.calls)
        self.assertIn(("restart_workers",), self.api.calls)

    def test_warp_commands(self) -> None:
        for action, method in (
            ("connect", "warp_connect"),
            ("disconnect", "warp_disconnect"),
            ("repair", "repair_warp_connection"),
        ):
            self.api.calls.clear()
            rc, out, _ = self.run_cli(["warp", action, "--no-color"])
            self.assertEqual(rc, 0, out)
            self.assertIn((method,), self.api.calls)

        rc, out, _ = self.run_cli(["warp", "status", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("WARP", out)
        self.assertIn("Connected", out)
        self.assertIn("2606:4700:103:3a0e::278:cb", out)
        rc, out, _ = self.run_cli(["warp", "--json"])
        self.assertEqual(json.loads(out)["connected"], True)

    def test_tor_commands(self) -> None:
        for action, expected in (("on", ("toggle_tor_service", True)), ("off", ("toggle_tor_service", False)), ("rotate", ("rotate_tor_circuit",))):
            self.api.calls.clear()
            rc, _, _ = self.run_cli(["tor", action])
            self.assertEqual(rc, 0)
            self.assertIn(expected, self.api.calls)
        rc, out, _ = self.run_cli(["tor", "status", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("Tor", out)
        self.assertIn("127.0.0.1:9050", out)
        self.api.state["egress"]["tor_active"] = True
        rc, out, _ = self.run_cli(["tor", "--no-color"])
        self.assertRegex(out, r"Active\s+yes")

    def test_proxy_commands(self) -> None:
        rc, out, _ = self.run_cli(["proxy", "status", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("Custom proxy pool", out)
        rc, _, _ = self.run_cli(["proxy", "rotate"])
        self.assertEqual(rc, 0)
        self.assertIn(("rotate_custom_proxy",), self.api.calls)
        rc, _, _ = self.run_cli(["proxy", "set", "10.0.0.5:8080", "--type", "http"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_egress_mode", "custom", "10.0.0.5:8080", "http"), self.api.calls)

        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                self.run_cli(["proxy"])
        self.assertEqual(cm.exception.code, 2)

    def test_endpoint_commands(self) -> None:
        from clean_endpoint import KNOWN_CLEAN_ENDPOINTS

        rc, out, _ = self.run_cli(["endpoint", "list", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out), list(KNOWN_CLEAN_ENDPOINTS))
        rc, out, _ = self.run_cli(["endpoint", "list", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn(str(KNOWN_CLEAN_ENDPOINTS[0]), out)

        self.api.results["test_clean_endpoints"] = {
            "ok": True,
            "message": "benchmarked",
            "endpoints": [
                {"endpoint": "slow.example:2408", "latency": 150.0},
                {"endpoint": "fast.example:2408", "latency": 20.0},
                {"endpoint": "dead.example:2408", "latency": None},
            ],
        }
        rc, out, _ = self.run_cli(["endpoint", "test", "--timeout", "0.5", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn(("test_clean_endpoints", 0.5), self.api.calls)
        self.assertIn("2/3 responded", out)
        self.assertLess(out.index("fast.example:2408"), out.index("slow.example:2408"))
        self.assertLess(out.index("slow.example:2408"), out.index("dead.example:2408"))
        self.assertIn("endpoint apply fast.example:2408", out)

        rc, out, _ = self.run_cli(["endpoint", "test", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual([e["endpoint"] for e in payload["endpoints"]], ["fast.example:2408", "slow.example:2408", "dead.example:2408"])

        rc, _, _ = self.run_cli(["endpoint", "apply", "162.159.192.1:2408"])
        self.assertEqual(rc, 0)
        self.assertIn(("set_clean_endpoint", "162.159.192.1:2408"), self.api.calls)
        rc, _, _ = self.run_cli(["endpoint", "reset"])
        rc2, _, _ = self.run_cli(["endpoint", "heal"])
        self.assertEqual((rc, rc2), (0, 0))
        self.assertIn(("reset_clean_endpoint",), self.api.calls)
        self.assertIn(("auto_heal_endpoint",), self.api.calls)

    def test_edge_commands(self) -> None:
        rc, out, _ = self.run_cli(["edge", "status", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("Cloudflare edge pool", out)
        self.assertIn("2606:4700:10::6814:2211", out)
        rc, out, _ = self.run_cli(["edge", "status", "--json"])
        self.assertEqual(json.loads(out)["pinned_edge"], "2606:4700:10::6814:2211")

        rc, _, _ = self.run_cli(["edge", "reroll"])
        rc2, _, _ = self.run_cli(["edge", "pin", "2606:4700:10::99"])
        self.assertEqual((rc, rc2), (0, 0))
        self.assertIn(("reroll_edge",), self.api.calls)
        self.assertIn(("set_edge_override", "2606:4700:10::99"), self.api.calls)

        self.api.results["refresh_edge_pool"] = {"ok": True, "message": "found", "pool": ["e1", "e2"]}
        rc, out, _ = self.run_cli(["edge", "pool", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("Found 2 live opencode.ai IPv6 edges", out)
        self.assertIn("e2", out)
        rc, out, _ = self.run_cli(["edge", "pool", "--json"])
        self.assertEqual(json.loads(out)["pool"], ["e1", "e2"])

    def test_setup_install_service_launch_and_maintenance(self) -> None:
        rc, out, _ = self.run_cli(["setup", "configure", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn(("bootstrap_run_step", "configure"), self.api.calls)
        self.assertIn("Setup steps", out)
        self.assertIn("Desktop runtime", out)
        self.assertIn("Protection services", out)

        rc, out, _ = self.run_cli(["setup", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["ok"], True)

        for argv, expected in (
            (["install"], ("install_or_repair",)),
            (["repair"], ("install_or_repair",)),
            (["service", "restart"], ("fix_opencode_service",)),
            (["launch", "desktop"], ("launch_desktop",)),
            (["launch", "cli"], ("launch_cli",)),
            (["clear-blacklist"], ("clear_blacklist",)),
        ):
            self.api.calls.clear()
            rc, out, _ = self.run_cli(argv)
            self.assertEqual(rc, 0, (argv, out))
            self.assertIn(expected, self.api.calls)

        self.api.calls.clear()
        rc, _, _ = self.run_cli(["deep-reset", "-y", "--json"])
        self.assertEqual(rc, 0)
        self.assertIn(("deep_reset_identity",), self.api.calls)

        self.api.calls.clear()
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            rc, out, _ = self.run_cli(["deep-reset", "--no-color"])
        self.assertEqual(rc, 1)
        self.assertIn("Cancelled", out)
        self.assertNotIn(("deep_reset_identity",), self.api.calls)

        rc, _, _ = self.run_cli(["uninstall", "-y", "--json"])
        self.assertEqual(rc, 0)
        self.assertIn(("uninstall_all",), self.api.calls)

        self.api.calls.clear()
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            rc, _, err = self.run_cli(["uninstall"])
        self.assertEqual(rc, 1)
        self.assertIn("--yes", err)
        self.assertNotIn(("uninstall_all",), self.api.calls)

    def test_about_and_version(self) -> None:
        rc, out, _ = self.run_cli(["about", "--no-color"])
        self.assertEqual(rc, 0)
        for needle in ("VoidPT", "v4.0.0", "limoonsdev", "Avatar (ShadowySphinX)", "MIT", "VoidPT status"):
            self.assertIn(needle, out)
        rc, out, _ = self.run_cli(["version", "--json"])
        self.assertEqual((rc, json.loads(out)), (0, {"name": "VoidPT", "version": "4.0.0"}))
        rc, out, _ = self.run_cli(["version"])
        self.assertEqual(out.strip(), "VoidPT 4.0.0")

    def test_backend_errors_are_reported(self) -> None:
        self.api.state_error = "state exploded"
        rc, out, _ = self.run_cli(["status", "--json"])
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(out), {"ok": False, "message": "RuntimeError: state exploded"})

        self.api.state_error = None

        def boom(*args):
            raise RuntimeError("nope")

        self.api.results["hop_now"] = boom
        rc, out, err = self.run_cli(["hop", "--no-color"])
        self.assertEqual(rc, 1)
        self.assertIn("[FAIL] RuntimeError: nope", err)
        self.assertEqual(out, "")

    def test_unknown_command_exits_with_usage_error(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                ouc_cli.main(["definitely-not-a-command"])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())

    def test_logs_tail_all_and_validation(self) -> None:
        self.log_paths["guard"].write_text("g1\ng2\ng3\n", encoding="utf-8")
        self.log_paths["proxy"].write_text("p1\np2\np3\np4\n", encoding="utf-8")
        rc, out, _ = self.run_cli(["logs", "proxy", "-n", "2", "--no-color"])
        self.assertEqual(rc, 0)
        self.assertIn("── proxy", out)
        self.assertIn("p3", out)
        self.assertIn("p4", out)
        self.assertNotIn("p1", out)

        rc, out, _ = self.run_cli(["logs", "-n", "2", "--no-color"])
        self.assertEqual(rc, 0)
        for header in ("── guard", "── keeper", "── opencode", "── proxy"):
            self.assertIn(header, out)
        self.assertIn("g2", out)
        self.assertIn("g3", out)
        self.assertNotIn("g1", out)
        self.assertIn("(no log lines yet)", out)

        rc, _, err = self.run_cli(["logs", "nope"])
        self.assertEqual(rc, 2)
        self.assertIn("Unknown log source", err)

        rc, _, err = self.run_cli(["logs", "all", "-f"])
        self.assertEqual(rc, 2)
        self.assertIn("Follow mode needs a single source", err)


# ---------------------------------------------------------------------------
# TUI tests
# ---------------------------------------------------------------------------


class TuiRenderTests(CliTestBase):
    def test_every_page_fits_inside_a_100x30_terminal(self) -> None:
        app = self.make_app(100, 30)
        expected = {
            "overview": "QUICK ACTIONS",
            "routing": "EGRESS MODE",
            "protection": "WORKERS & PROTECTION",
            "diagnostics": "RECOMMENDED FIXES",
            "logs": "1 guard",
            "setup": "ONBOARDING",
        }
        for page in ouc_cli.PAGE_ORDER:
            with self.subTest(page=page):
                app.page = page
                rows = app._render_frame()
                self.assertEqual(len(rows), 30)
                for row in rows:
                    self.assertLessEqual(ouc_cli.vlen(row), 100, row)
                text = ouc_cli._strip_ansi("\n".join(rows))
                self.assertIn(expected[page], text)
        app.page = "overview"
        overview = self.render_text(app)
        self.assertIn("OpenCode needs attention", overview)
        self.assertIn("Fix: WARP is disconnected", overview)
        self.assertIn("Rotate now", overview)

    def test_every_page_fits_inside_narrow_terminals(self) -> None:
        for width, height in ((80, 24), (64, 16)):
            app = self.make_app(width, height)
            for page in ouc_cli.PAGE_ORDER:
                with self.subTest(page=page, size=(width, height)):
                    app.page = page
                    rows = app._render_frame()
                    self.assertEqual(len(rows), height)
                    for row in rows:
                        self.assertLessEqual(ouc_cli.vlen(row), width, row)
            app.page = "overview"

    def test_overview_shows_full_quick_action_list_and_scrolls_to_selection(self) -> None:
        app = self.make_app(100, 30)
        app.page = "overview"
        text = self.render_text(app)
        self.assertIn("Rotate now", text)
        self.assertIn("Fix everything", text)
        self.assertIn("▸ Fix: WARP is disconnected", text)

        app.sel["overview"] = 6  # last action: Refresh
        rows = app._render_frame()
        text = ouc_cli._strip_ansi("\n".join(rows))
        self.assertIn("▸ Refresh", text)
        self.assertGreater(app.scroll["overview"], 0)

    def test_no_color_tui_uses_plain_markers(self) -> None:
        app = self.make_app(100, 30, color=False)
        app.page = "protection"
        rows = app._render_frame()
        joined = "\n".join(rows)
        self.assertNotIn("\x1b[", joined)
        text = ouc_cli._strip_ansi(joined)
        self.assertIn("> ● ON WARP Keeper", text)
        self.assertIn("○ OFF Strict fail-closed mode", text)

    def test_modal_overlays_help_prompt_confirm_pager(self) -> None:
        app = self.make_app(100, 30)
        # Help
        app._handle_key("?")
        self.assertEqual(app.modal["kind"], "help")
        text = self.render_text(app)
        self.assertIn("Help — keys & commands", text)
        self.assertIn("NAVIGATION", text)
        self.assertRegex(text, r"Help — keys & commands\s+\(1-24 of \d+\)")
        self.assertIn("Esc / Enter close", text)
        app.running = True
        app._handle_key("pgdn")
        self.assertEqual(app.modal["scroll"], min(app.modal["_page"], app.modal["_max_scroll"]))
        app._handle_key("end")
        self.assertEqual(app.modal["scroll"], app.modal["_max_scroll"])
        app._handle_key("q")  # closes modal, must not quit
        self.assertIsNone(app.modal)
        self.assertTrue(app.running)

        # Prompt
        captured: list[str] = []
        app._prompt("Proxy address", "127.0.0.1:10808", captured.append)
        text = self.render_text(app)
        self.assertIn("Edit", text)
        self.assertIn("▸ 127.0.0.1:10808█", text)
        app._handle_key("backspace")
        self.assertEqual(app.modal["value"], "127.0.0.1:1080")
        app._handle_key("ctrl-u")
        self.assertEqual(app.modal["value"], "")
        for ch in "10.0.0.5:8080":
            app._handle_key(ch)
        app._handle_key("enter")
        self.assertIsNone(app.modal)
        self.assertEqual(captured, ["10.0.0.5:8080"])

        # Confirm
        confirmed: list[int] = []
        app._confirm("Delete everything?", lambda: confirmed.append(1))
        text = self.render_text(app)
        self.assertIn("Confirm", text)
        self.assertIn("Delete everything?", text)
        app._handle_key("n")
        self.assertIsNone(app.modal)
        self.assertEqual(confirmed, [])
        app._confirm("Delete everything?", lambda: confirmed.append(1))
        app._handle_key("Y")
        self.assertEqual(confirmed, [1])

        # Pager
        app._open_pager("Doctor", [f"line {i}" for i in range(60)])
        rows = app._render_frame()
        for row in rows:
            self.assertLessEqual(ouc_cli.vlen(row), 100)
        text = ouc_cli._strip_ansi("\n".join(rows))
        self.assertIn("Doctor", text)
        self.assertIn("line 0", text)
        self.assertGreater(app.modal["_max_scroll"], 0)
        app._handle_key("pgdn")
        self.assertEqual(app.modal["scroll"], app.modal["_page"])
        app._handle_key("end")
        self.assertEqual(app.modal["scroll"], app.modal["_max_scroll"])
        self.assertIn("line 59", self.render_text(app))
        app._handle_key("esc")
        self.assertIsNone(app.modal)

    def test_diagnostics_shows_issue_detail_and_pager_about(self) -> None:
        app = self.make_app(100, 30)
        app.page = "diagnostics"
        text = self.render_text(app)
        self.assertIn("Traffic can't go through Cloudflare right now.", text)
        self.assertIn("Fix: WARP is disconnected", text)
        self.assertIn("Run doctor", text)

        app._handle_key("r")
        self.assertTrue(app.wake.is_set())
        self.assertTrue(app.force_next)


# ---------------------------------------------------------------------------
# TUI interaction tests
# ---------------------------------------------------------------------------


class TuiInteractionTests(CliTestBase):
    def test_page_navigation_and_log_source_keys(self) -> None:
        app = self.make_app(100, 30)
        self.assertEqual(app.page, "overview")
        app._handle_key("tab")
        self.assertEqual(app.page, "routing")
        app._handle_key("tab")
        self.assertEqual(app.page, "protection")
        app._handle_key("shift-tab")
        self.assertEqual(app.page, "routing")
        app._handle_key("4")
        self.assertEqual(app.page, "diagnostics")
        app._handle_key("5")
        self.assertEqual(app.page, "logs")
        self.assertEqual(app.log_idx, 0)

        app._handle_key("2")
        self.assertEqual((app.page, app.log_idx), ("logs", 1))
        app._handle_key("right")
        self.assertEqual(app.log_idx, 2)
        app._handle_key("left")
        self.assertEqual(app.log_idx, 1)
        app._handle_key("]")
        self.assertEqual(app.log_idx, 2)
        app._handle_key("[")
        self.assertEqual(app.log_idx, 1)
        app._handle_key("4")
        self.assertEqual((app.page, app.log_idx), ("logs", 3))

        app._handle_key("6")
        self.assertEqual(app.page, "setup")
        self.assertEqual(app.bootstrap_ts, 0.0)
        app._handle_key("esc")
        self.assertEqual(app.page, "overview")
        app._handle_key("esc")
        self.assertEqual(app.page, "overview")

        app.running = True
        app._handle_key("q")
        self.assertFalse(app.running)
        app.running = True
        app._handle_key("ctrl-c")
        self.assertFalse(app.running)

    def test_selection_moves_clamps_and_wraps_pages(self) -> None:
        app = self.make_app(100, 30)
        app.page = "overview"
        items = app._items_for("overview")
        n = len(items)
        self.assertEqual(n, 7)
        app._handle_key("down")
        self.assertEqual(app.sel["overview"], 1)
        app._handle_key("end")
        self.assertEqual(app.sel["overview"], n - 1)
        app._handle_key("down")
        self.assertEqual(app.sel["overview"], n - 1)
        app._handle_key("up")
        self.assertEqual(app.sel["overview"], n - 2)
        app._handle_key("home")
        self.assertEqual(app.sel["overview"], 0)
        app._handle_key("up")
        self.assertEqual(app.sel["overview"], 0)
        app._handle_key("pgdn")
        self.assertGreater(app.sel["overview"], 0)
        app._handle_key("pgup")
        self.assertEqual(app.sel["overview"], 0)

        app._handle_key("tab")  # routing
        items = app._items_for("routing")
        idx = next(i for i, it in enumerate(items) if it["id"] == "clean:test")
        app.sel["routing"] = idx
        app.toast = None
        app._handle_key("enter")  # benchmark clean endpoints (async action)
        self.assertTrue(self.wait_until(lambda: ("test_clean_endpoints", 1.2) in self.api.calls))
        self._wait_idle(app)
        app._handle_key("end")
        self.assertEqual(app.sel["routing"], len(app._items_for("routing")) - 1)

    def test_overview_enter_runs_selected_fix(self) -> None:
        app = self.make_app(100, 30)
        app.page = "overview"
        app.toast = None
        app.force_next = False
        app._handle_key("enter")  # first item is the bad issue's fix: connect_warp
        self.assertTrue(self.wait_until(lambda: ("fix_issue", "connect_warp") in self.api.calls))
        self.assertTrue(self.wait_until(lambda: app.busy == "" and app.toast is not None and app.force_next))
        self.assertTrue(app.toast["ok"])
        self.assertIn("fix_issue ok", app.toast["text"])

    def test_routing_custom_proxy_prompt_submits_with_type(self) -> None:
        app = self.make_app(100, 30)
        app.page = "routing"
        items = app._routing_items()
        idx = next(i for i, it in enumerate(items) if it["id"] == "custom:set")
        app.sel["routing"] = idx
        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "prompt")
        self.assertEqual(app.modal["value"], "127.0.0.1:10808")
        app._handle_key("ctrl-u")
        for ch in "10.0.0.5:8080 http":
            app._handle_key(ch)
        app.toast = None
        app._handle_key("enter")
        self.assertIsNone(app.modal)
        self.assertTrue(self.wait_until(lambda: ("set_egress_mode", "custom", "10.0.0.5:8080", "http") in self.api.calls))
        self.assertTrue(self.wait_until(lambda: app.busy == "" and app.toast is not None))
        self.assertTrue(app.toast["ok"])

        app.toast = None
        app._submit_custom_proxy("   ")
        self.assertFalse(app.toast["ok"])
        self.assertIn("No proxy address entered", app.toast["text"])

    def test_routing_switch_mode_and_empty_prompt_cancel(self) -> None:
        app = self.make_app(100, 30)
        app.page = "routing"
        items = app._routing_items()
        idx = next(i for i, it in enumerate(items) if it["id"] == "mode:tor")
        app.sel["routing"] = idx
        app._handle_key("enter")
        self.assertTrue(self.wait_until(lambda: ("set_egress_mode", "tor") in self.api.calls))

        # Prompt cancelled with Esc leaves no further backend call.
        idx = next(i for i, it in enumerate(items) if it["id"] == "custom:set")
        app.sel["routing"] = idx
        self._wait_idle(app)
        self.api.calls.clear()
        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "prompt")
        app._handle_key("esc")
        self.assertIsNone(app.modal)
        self.assertEqual(self.api.calls, [])

    def _wait_idle(self, app) -> None:
        self.assertTrue(self.wait_until(lambda: app.busy == "" and app.toast is not None))

    def test_busy_guard_blocks_second_action(self) -> None:
        app = self.make_app(100, 30)
        app.busy = "Rotating egress identity…"
        app.toast = None
        before = len(self.api.calls)
        app._act("Second action", lambda: self.api.calls.append(("should_not_run",)))
        self.assertIsNotNone(app.toast)
        self.assertFalse(app.toast["ok"])
        self.assertIn("Still running", app.toast["text"])
        self.assertEqual(len(self.api.calls), before)
        app.busy = ""

    def test_protection_confirm_guards_danger_actions(self) -> None:
        app = self.make_app(100, 30)
        app.page = "protection"
        items = app._protection_items()
        deep_idx = next(i for i, it in enumerate(items) if it["id"] == "deep-reset")
        app.sel["protection"] = deep_idx
        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "confirm")
        app._handle_key("n")
        self.assertIsNone(app.modal)
        self.assertNotIn(("deep_reset_identity",), self.api.calls)

        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "confirm")
        app.toast = None
        app._handle_key("y")
        self.assertTrue(self.wait_until(lambda: ("deep_reset_identity",) in self.api.calls))
        self._wait_idle(app)
        self.assertTrue(app.toast["ok"])

        un_idx = next(i for i, it in enumerate(items) if it["id"] == "uninstall")
        app.sel["protection"] = un_idx
        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "confirm")
        app._handle_key("y")
        self.assertTrue(self.wait_until(lambda: ("uninstall_all",) in self.api.calls))
        self._wait_idle(app)
        self.assertTrue(app.toast["ok"])

    def test_protection_toggle_calls_backend(self) -> None:
        app = self.make_app(100, 30)
        app.page = "protection"
        items = app._protection_items()
        firewall_idx = next(i for i, it in enumerate(items) if it["id"] == "firewall")
        app.sel["protection"] = firewall_idx
        app._handle_key("enter")
        self.assertTrue(self.wait_until(lambda: ("toggle_firewall", True) in self.api.calls))

        items = app._protection_items()
        keeper_idx = next(i for i, it in enumerate(items) if it["id"] == "keeper")
        app.sel["protection"] = keeper_idx
        self._wait_idle(app)
        app._handle_key("enter")
        self.assertTrue(self.wait_until(lambda: ("toggle_worker", "keeper", False) in self.api.calls))

    def test_quick_keys_hop_fix_refresh_and_warp_toggle(self) -> None:
        app = self.make_app(100, 30)
        app.toast = None
        app._handle_key("h")
        self.assertTrue(self.wait_until(lambda: ("hop_now",) in self.api.calls))
        self._wait_idle(app)
        app.toast = None
        app._handle_key("f")
        self.assertTrue(self.wait_until(lambda: ("fix_everything",) in self.api.calls))
        self._wait_idle(app)

        app.wake.clear()
        app.force_next = False
        app._handle_key("r")
        self.assertTrue(app.force_next)
        self.assertTrue(app.wake.is_set())
        self.assertTrue(app.toast["ok"])

        app.toast = None
        app._do_warp_toggle()
        self.assertTrue(self.wait_until(lambda: ("warp_disconnect",) in self.api.calls))
        self._wait_idle(app)

        app.state["warp"]["connected"] = False
        app.toast = None
        app._do_warp_toggle()
        self.assertTrue(self.wait_until(lambda: ("warp_connect",) in self.api.calls))
        self._wait_idle(app)
        self.assertTrue(app.toast["ok"])

    def test_logs_scroll_source_switch_and_live_tail(self) -> None:
        self.log_paths["guard"].write_text("\n".join(f"g{i}" for i in range(60)) + "\n", encoding="utf-8")
        self.log_paths["keeper"].write_text("\n".join(f"k{i}" for i in range(60)) + "\n", encoding="utf-8")
        self.log_paths["proxy"].write_text("\n".join(f"p{i}" for i in range(60)) + "\n", encoding="utf-8")

        app = self.make_app(100, 30)
        app.page = "logs"
        text = self.render_text(app)
        self.assertEqual(app._logs_visible, 23)
        self.assertEqual(app._logs_max_back, 37)
        lines = [line.strip() for line in text.splitlines()]
        self.assertIn("g59", lines)
        self.assertNotIn("g0", lines)

        app._handle_key("up")
        self.assertEqual(app.log_back, 1)
        text = self.render_text(app)
        lines = [line.strip() for line in text.splitlines()]
        self.assertIn("1 lines back", text)
        self.assertIn("g58", lines)
        self.assertNotIn("g59", lines)
        self.assertIn("g36", lines)

        app._handle_key("pgup")
        self.assertEqual(app.log_back, 1 + 22)
        app._handle_key("home")
        self.assertEqual(app.log_back, 37)
        text = self.render_text(app)
        lines = [line.strip() for line in text.splitlines()]
        self.assertIn("g0", lines)
        self.assertIn("g22", lines)
        self.assertNotIn("g59", lines)

        app._handle_key("end")
        self.assertEqual(app.log_back, 0)
        lines = [line.strip() for line in self.render_text(app).splitlines()]
        self.assertIn("g59", lines)
        self.assertIn("● LIVE", self.render_text(app))

        app._handle_key("right")
        self.assertEqual((app.log_idx, app.log_back), (1, 0))
        text = self.render_text(app)
        self.assertIn("k59", text)
        self.assertIn("2 keeper", text)

        app._handle_key("4")
        self.assertEqual(app.log_idx, 3)
        self.assertIn("p59", self.render_text(app))

        # Scrolling down at the bottom stays at live.
        app._handle_key("down")
        self.assertEqual(app.log_back, 0)

    def test_logs_empty_file_message(self) -> None:
        app = self.make_app(100, 30)
        app.page = "logs"
        text = self.render_text(app)
        self.assertIn("(no log lines yet", text)

    def test_setup_enter_runs_selected_step(self) -> None:
        app = self.make_app(100, 30)
        app.page = "setup"
        text = self.render_text(app)
        self.assertIn("2/4 ready", text)
        self.assertIn("Cloudflare WARP", text)
        items = app._setup_items()
        idx = next(i for i, it in enumerate(items) if it["id"] == "setup:warp")
        app.sel["setup"] = idx
        app._handle_key("enter")
        self.assertTrue(self.wait_until(lambda: ("bootstrap_run_step", "warp") in self.api.calls))
        self._wait_idle(app)

    def test_about_item_opens_pager(self) -> None:
        app = self.make_app(100, 30)
        app.page = "setup"
        items = app._setup_items()
        idx = next(i for i, it in enumerate(items) if it["id"] == "about")
        app.sel["setup"] = idx
        app._handle_key("enter")
        self.assertEqual(app.modal["kind"], "pager")
        self.assertEqual(app.modal["title"], "About & credits")
        text = self.render_text(app)
        self.assertIn("limoonsdev", text)
        self.assertIn("Avatar (ShadowySphinX)", text)


class FakeMsvcrt:
    """Scripted stand-in for the Windows msvcrt console reader.

    Each script entry is either a character or ``(char, delay)`` where delay
    is the number of ``kbhit()`` polls that report "no key" first.
    """

    def __init__(self, script) -> None:
        self.queue: list[list] = []
        for item in script:
            if isinstance(item, tuple):
                self.queue.append([int(item[1]), item[0]])
            else:
                self.queue.append([0, item])

    def kbhit(self) -> bool:
        if not self.queue:
            return False
        if self.queue[0][0] > 0:
            self.queue[0][0] -= 1
            return False
        return True

    def getwch(self) -> str:
        if not self.queue or self.queue[0][0] > 0:
            raise AssertionError("getwch() called without a ready key")
        return self.queue.pop(0)[1]


class KeyReaderWindowsTests(unittest.TestCase):
    def make_reader(self, script, **overrides):
        fake = FakeMsvcrt(script)
        reader = ouc_cli.KeyReader(windows=True)
        for name, value in overrides.items():
            setattr(reader, name, value)
        return reader, fake

    def read_one(self, script, **overrides):
        reader, fake = self.make_reader(script, **overrides)
        with mock.patch.dict(sys.modules, {"msvcrt": fake}):
            key = reader._read_windows(0.5)
        return key, fake

    def test_arrow_keys_use_scan_code_even_when_it_arrives_delayed(self) -> None:
        pairs = (
            ("H", "up"), ("P", "down"), ("K", "left"), ("M", "right"),
            ("G", "home"), ("O", "end"), ("I", "pgup"), ("Q", "pgdn"),
        )
        for prefix in ("\xe0", "\x00"):
            for code, expected in pairs:
                with self.subTest(prefix=repr(prefix), code=code):
                    reader, fake = self.make_reader([prefix, (code, 2)])
                    with mock.patch.dict(sys.modules, {"msvcrt": fake}):
                        self.assertEqual(reader._read_windows(0.5), expected)
                    self.assertEqual(fake.queue, [])

    def test_sequence_of_arrow_keys_does_not_leak_scan_codes(self) -> None:
        reader, fake = self.make_reader(["\xe0", "H", "\xe0", "P", "\xe0", "H"])
        with mock.patch.dict(sys.modules, {"msvcrt": fake}):
            keys = [reader._read_windows(0.1) for _ in range(4)]
        self.assertEqual(keys, ["up", "down", "up", None])

    def test_delayed_scan_code_does_not_leak_as_character(self) -> None:
        # Previously the prefix returned "" and the pending "H" leaked next.
        reader, fake = self.make_reader(["\xe0", ("H", 4)])
        with mock.patch.dict(sys.modules, {"msvcrt": fake}):
            first = reader._read_windows(0.05)
            second = reader._read_windows(0.05)
        self.assertEqual(first, "up")
        self.assertIsNone(second)

    def test_lowercase_scan_codes_and_missing_code(self) -> None:
        self.assertEqual(ouc_cli._map_win_scan("h"), "up")
        self.assertEqual(ouc_cli._map_win_scan("P"), "down")
        self.assertEqual(ouc_cli._map_win_scan("?"), "")
        self.assertEqual(ouc_cli._map_win_scan(""), "")
        reader, fake = self.make_reader(["\xe0"], SCAN_WAIT=0.01)
        with mock.patch.dict(sys.modules, {"msvcrt": fake}):
            self.assertEqual(reader._read_windows(0.2), "")

    def test_vt_escape_sequences(self) -> None:
        cases = [
            (["\x1b", "[", "A"], "up"),
            (["\x1b", "[", "B"], "down"),
            (["\x1b", "[", "C"], "right"),
            (["\x1b", "[", "D"], "left"),
            (["\x1b", "O", "A"], "up"),
            (["\x1b", "O", "B"], "down"),
            (["\x1b", "[", "5", "~"], "pgup"),
            (["\x1b", "[", "6", "~"], "pgdn"),
            (["\x1b", "[", "H"], "home"),
            (["\x1b", "[", "F"], "end"),
            (["\x1b", "[", "Z"], "shift-tab"),
            (["\x1b", "[", "1", ";", "5", "A"], "up"),
        ]
        for script, expected in cases:
            with self.subTest(script=script):
                key, _ = self.read_one(script)
                self.assertEqual(key, expected)
        # Characters of one sequence can arrive in separate console polls.
        key, _ = self.read_one(["\x1b", ("[", 2), ("B", 3)])
        self.assertEqual(key, "down")

    def test_plain_keys_and_lone_escape(self) -> None:
        cases = [
            (["\r"], "enter"),
            (["\n"], "enter"),
            (["\t"], "tab"),
            (["\x08"], "backspace"),
            (["\x7f"], "backspace"),
            (["\x15"], "ctrl-u"),
            (["\x0c"], "ctrl-l"),
            (["\x03"], "ctrl-c"),
            (["j"], "j"),
            (["k"], "k"),
            (["?"], "?"),
        ]
        for script, expected in cases:
            with self.subTest(script=script):
                key, _ = self.read_one(script)
                self.assertEqual(key, expected)
        key, _ = self.read_one(["\x1b"], ESC_WAIT=0.02)
        self.assertEqual(key, "esc")

    def test_arrow_keys_drive_tui_selection(self) -> None:
        reader, fake = self.make_reader(["\xe0", ("P", 2), "\xe0", "P", "\xe0", "H"])
        api = FakeApi()
        app = ouc_cli.TuiApp(api)
        app.state = api.get_state()
        app.bootstrap = api.get_bootstrap_state()
        app.running = True
        with mock.patch.dict(sys.modules, {"msvcrt": fake}):
            for _ in range(3):
                key = reader._read_windows(0.3)
                if key:
                    app._handle_key(key)
        self.assertEqual(app.sel["overview"], 1)


class CliHookTests(unittest.TestCase):
    def test_avatar_ui_cli_flags_forward_to_ouc_cli(self) -> None:
        import avatar_ui

        with mock.patch.object(avatar_ui, "_attach_parent_console"), mock.patch.object(
            ouc_cli, "main", return_value=7
        ) as fake_main:
            self.assertEqual(avatar_ui._run_cli_mode(["--cli", "status", "--no-color"]), 7)
            fake_main.assert_called_once_with(["status", "--no-color"])
            fake_main.reset_mock()
            self.assertEqual(avatar_ui._run_cli_mode(["--tui", "--page", "routing"]), 7)
            fake_main.assert_called_once_with(["tui", "--page", "routing"])
            fake_main.reset_mock()
            self.assertIsNone(avatar_ui._run_cli_mode(["not-a-flag"]))

    def test_parser_accepts_common_flags_after_nested_actions(self) -> None:
        parser = ouc_cli.build_parser()
        ns = parser.parse_args(["endpoint", "test", "--json", "--no-color"])
        self.assertTrue(ns.json)
        self.assertTrue(ns.no_color)
        self.assertEqual(ns.command, "endpoint")
        self.assertEqual(ns.action, "test")
        ns = parser.parse_args(["--json", "edge", "pool"])
        self.assertTrue(ns.json)
        self.assertEqual(ns.action, "pool")
        ns = parser.parse_args(["about", "--no-color"])
        self.assertTrue(ns.no_color)
        self.assertFalse(ns.json)


if __name__ == "__main__":
    unittest.main()
