import type {
  ActionResult,
  AppState,
  BootstrapState,
  EgressMode,
  HealthState,
} from "./types";

const now = () => Math.floor(Date.now() / 1000);

const EDGE_POOL = [
  "2606:4700:10::6816:4a1",
  "2606:4700:10::6816:4b2",
  "2606:4700:10::ac42:9f1",
  "2606:4700:10::ac42:a02",
  "2606:4700:3033::6815:1b6",
  "2606:4700:3033::6815:2c7",
];

const HEALTH_OK: HealthState = {
  status: "ok",
  title: "Everything is working",
  sub: "OpenCode is connected through Cloudflare WARP and rotates automatically when you hit the limit.",
  issues: [],
};

const BOOTSTRAP_STEPS: BootstrapState["steps"] = [
  {
    id: "core",
    title: "Desktop runtime",
    description: "Background workers, shims and local proxy lane",
    state: "ready",
    detail: "Bundled and deployed",
    required: true,
  },
  {
    id: "opencode",
    title: "OpenCode",
    description: "Desktop app and command line tools",
    state: "ready",
    detail: "Detected on this PC",
    required: true,
  },
  {
    id: "warp",
    title: "Cloudflare WARP",
    description: "IPv6 /64 egress rotation provider",
    state: "ready",
    detail: "Connected · WireGuard",
    required: true,
  },
  {
    id: "configure",
    title: "Protection services",
    description: "Keeper, Zen Guard and auto-resume",
    state: "ready",
    detail: "Armed at logon",
    required: true,
  },
];

export function createMockState(): AppState {
  return {
    warp: {
      installed: true,
      bin: "C:\\Program Files\\Cloudflare\\Cloudflare WARP\\warp-cli.exe",
      connected: true,
      mode: "warp",
      egress_mode: "warp",
      status_text: "Connected",
      adapter_v6: "2606:4700:110:8a1e::1",
      egress_v6: "2606:4700:110:8a1e:6d4f:9a2b:1c3d:7e8f",
      egress_ip: "2606:4700:110:8a1e:6d4f:9a2b:1c3d:7e8f",
      egress_prefix: "2606:4700:110:8a1e::/64",
      is_cf: true,
      checking_egress: false,
      rotating: false,
    },
    services: {
      keeper_running: true,
      guard_running: true,
      keeper_task: true,
      guard_task: true,
      proxy_listening: true,
      proxy_port: 41987,
      firewall_installed: false,
      is_admin: true,
      auto_resume: true,
      keeper_heartbeat: 8,
      guard_heartbeat: 14,
    },
    lane: {
      pinned_edge: "2606:4700:10::6816:4a1",
      edge_override: "auto",
      edge_pool: EDGE_POOL,
      strict_mode: false,
      cli_path: "C:\\Users\\you\\AppData\\Local\\Programs\\opencode\\opencode.exe",
      desktop_path: "C:\\Users\\you\\AppData\\Local\\Programs\\ai.opencode.desktop\\OpenCode.exe",
      path_wired: true,
      desktop_service_wired: true,
      scripts_installed: true,
    },
    stats: {
      hops: 37,
      blacklist_count: 2,
      blacklist: ["2606:4700:110:8a1e::/64", "2606:4700:3033::6815:1b6::/64"],
      last_hop: now() - 18 * 60,
      failed_hops: 0,
      backoff_until: 0,
      db: { projects: 5, sessions: 41, messages: 1284 },
      log_size_bytes: 2_743_112,
    },
    logs: {
      guard: [
        "[12:41:08] watchdog tick · scanning opencode.log offset 2,743,112",
        "[12:41:08] no quota wall detected · 37 hops lifetime",
        "[12:07:22] QUOTA_EXCEEDED detected for 2606:4700:110:8a1e::/64",
        "[12:07:22] blacklisted prefix · requesting fresh identity",
        "[12:07:31] WARP reconnected · new /64 2606:4700:110:8a1e::/64",
        "[12:07:34] public egress confirmed · rotation counted",
        "[12:07:35] auto-resume sent \"continue\" to OpenCode",
      ],
      keeper: [
        "[12:41:20] keeper tick · tunnel healthy",
        "[12:41:20] proxy listening on 127.0.0.1:41987",
        "[12:41:20] pinned edge 2606:4700:10::6816:4a1 · failover pool 6",
        "[12:37:02] probe opencode.ai via local proxy · 200 OK · 142 ms",
        "[12:22:47] session keys renewed successfully",
      ],
      opencode: [
        "timestamp=2026-11-19T12:41:20.113Z level=INFO service=server message=\"session stream attached\"",
        "timestamp=2026-11-19T12:41:19.802Z level=INFO run=8f21 message=\"tool call completed\"",
        "timestamp=2026-11-19T12:41:12.440Z level=INFO service=server message=\"POST /session/prompt 200\"",
        "timestamp=2026-11-19T12:07:22.019Z level=ERROR run=5aa1 message=\"free limit reached\"",
        "timestamp=2026-11-19T12:07:35.655Z level=INFO run=5aa1 message=\"session resumed\"",
      ],
      proxy: [
        "[12:41:20] connect opencode.ai:443 → edge 2606:4700:10::6816:4a1 · ok",
        "[12:41:19] stream completed · 184.2 KB · 1.8s",
        "[12:37:02] probe · direct fallback not required",
        "[12:22:46] tunnel repair skipped · route healthy",
      ],
    },
    egress: {
      mode: "warp",
      warp_scope: "tun",
      custom_proxy: "127.0.0.1:10808",
      custom_type: "socks5",
      custom_pool_count: 3,
      custom_current_node: "127.0.0.1:10808 (#1/3)",
      tor_active: true,
      tor_target: "127.0.0.1:9050",
      tor_running: true,
      clean_endpoints: [
        "162.159.192.1:2408",
        "162.159.192.2:2408",
        "162.159.192.5:500",
        "188.114.96.3:4500",
        "188.114.97.7:2408",
      ],
    },
    proxy: {
      fallback_active: false,
      fallback_age: null,
      errors_5m: 0,
      fallbacks_5m: 0,
      stream_resets_5m: 0,
      active_connections: 3,
      total_requests: 8_412,
      last_event: { kind: "ok", host: "opencode.ai", ts: now() - 4 },
    },
    auto_repair: {
      enabled: true,
      status: "Watching for connection problems",
      max_per_hour: 6,
      actions: [
        {
          ts: now() - 3400,
          action: "hop",
          reason: "The local proxy could not reach opencode.ai",
          ok: true,
          message: "Rotated to a fresh /64",
        },
        {
          ts: now() - 7200,
          action: "connect_warp",
          reason: "WARP is disconnected",
          ok: true,
          message: "WARP reconnected in TUN scope",
        },
      ],
    },
    probe: { ok: true, code: "ok", ms: 142, ts: now(), checking: false },
    health: { ...HEALTH_OK, issues: [] },
  };
}

let state = createMockState();
let actionTimer: ReturnType<typeof setTimeout> | null = null;

function action(message: string, mutate?: () => void): ActionResult {
  if (mutate) mutate();
  return { ok: true, message };
}

function readOnboarding(): boolean {
  try {
    return window.localStorage.getItem("ocwnl.mock.onboarded") === "1";
  } catch {
    return false;
  }
}

function mockBootstrap(): BootstrapState {
  const onboarded = readOnboarding();
  return {
    onboarding_complete: onboarded,
    ready: true,
    needs_setup: !onboarded,
    environment: {
      warp: true,
      opencode_cli: true,
      opencode_desktop: true,
      scripts_installed: true,
      path_wired: true,
      keeper_task: true,
      guard_task: true,
      admin: true,
      desktop_wired: true,
    },
    steps: BOOTSTRAP_STEPS,
    version: "4.0.0",
    install_dir: "C:\\Users\\you\\AppData\\Local\\VoidPT",
  };
}

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export async function callMock<T>(method: string, ...args: unknown[]): Promise<T> {
  switch (method) {
    case "get_state":
      state.probe = { ...state.probe, ts: now(), ms: 120 + Math.round(Math.random() * 40) };
      return structuredClone(state) as T;
    case "get_bootstrap_state":
      return mockBootstrap() as T;
    case "get_app_meta":
      return {
        name: "VoidPT",
        version: "4.0.0",
        author: "limoonsdev",
        author_url: "https://github.com/limoonsdev",
        credits: "UI foundation inspired by Opencode Unlimited by Avatar (ShadowySphinX)",
        credits_url: "https://github.com/ShadowySphinX",
        license: "MIT",
        tagline: "Unlimited sessions. Zero friction.",
      } as T;
    case "bootstrap_run_step": {
      await delay(650);
      return {
        ok: true,
        message: `${String(args[0] ?? "step")} is ready.`,
      } as T;
    }
    case "complete_onboarding":
      try {
        window.localStorage.setItem("ocwnl.mock.onboarded", "1");
      } catch {
        /* noop */
      }
      return { ok: true, message: "Setup complete." } as T;
    case "get_window_state":
      return { maximized: false } as T;
    case "window_minimize":
    case "window_toggle_maximize":
    case "window_close":
    case "window_start_drag":
    case "window_resize":
      return { ok: true, message: "" } as T;
    case "set_egress_mode": {
      const mode = String(args[0] ?? "warp") as EgressMode;
      return action(`Active egress switched to ${mode.toUpperCase()}`, () => {
        state.egress.mode = mode;
        state.warp.egress_mode = mode;
      }) as T;
    }
    case "set_warp_scope": {
      const scope = String(args[0] ?? "tun") === "tun" ? "tun" : "isolated";
      return action(`WARP scope set to ${scope === "tun" ? "Full System TUN" : "App-Only (Isolated)"}`, () => {
        state.egress.warp_scope = scope;
      }) as T;
    }
    case "toggle_worker": {
      const worker = String(args[0] ?? "keeper");
      const enable = Boolean(args[1]);
      return action(`${worker === "keeper" ? "WARP Keeper" : "Zen Guard"} ${enable ? "started" : "stopped"}`, () => {
        if (worker === "keeper") state.services.keeper_running = enable;
        if (worker === "guard") state.services.guard_running = enable;
      }) as T;
    }
    case "toggle_desktop_service_proxy":
      return action(`Desktop proxy ${args[0] ? "wired" : "disconnected"}`, () => {
        state.lane.desktop_service_wired = Boolean(args[0]);
      }) as T;
    case "toggle_firewall":
      return action(`Firewall kill-switch ${args[0] ? "installed" : "removed"}`, () => {
        state.services.firewall_installed = Boolean(args[0]);
      }) as T;
    case "toggle_strict_mode":
      return action(`Strict mode ${args[0] ? "enabled" : "disabled"}`, () => {
        state.lane.strict_mode = Boolean(args[0]);
      }) as T;
    case "toggle_auto_resume":
      return action(`Auto-resume ${args[0] ? "enabled" : "disabled"}`, () => {
        state.services.auto_resume = Boolean(args[0]);
      }) as T;
    case "toggle_auto_repair":
      return action(`Auto-repair ${args[0] ? "enabled" : "disabled"}`, () => {
        state.auto_repair.enabled = Boolean(args[0]);
      }) as T;
    case "toggle_autostart":
      return action("Logon auto-start updated") as T;
    case "hop_now":
      return action("Rotated /64: 2606:4700:110:8a1e::/64 → 2606:4700:110:9c22::/64", () => {
        state.stats.hops += 1;
        state.stats.last_hop = now();
      }) as T;
    case "fix_everything":
    case "install_or_repair":
      return action("Everything is installed and verified.") as T;
    case "repair_warp_connection":
      return action("WARP session renewed and connected.") as T;
    case "fix_opencode_service":
      return action("OpenCode service restarted at 127.0.0.1:4096.") as T;
    case "deep_reset_identity":
      return action("Deep reset complete. Sessions preserved. Rotated WARP IP.") as T;
    case "launch_desktop":
      return action("Launched OpenCode Desktop through the protected lane.") as T;
    case "launch_cli":
      return action("Opened OpenCode CLI terminal via Zen Lane.") as T;
    case "clear_blacklist":
      return action("Cleared /64 blacklist.") as T;
    case "reroll_edge":
      return action("Re-rolled Cloudflare edge.") as T;
    case "refresh_edge_pool":
      return action("Found 6 live opencode.ai IPv6 edges.", () => {
        state.stats.blacklist_count = state.stats.blacklist.length;
      }) as T;
    case "test_clean_endpoints":
      await delay(900);
      return {
        ok: true,
        endpoints: (state.egress.clean_endpoints || []).map((endpoint, index) => ({
          endpoint,
          latency: 24 + index * 11 + Math.round(Math.random() * 9),
        })),
      } as T;
    case "clear_blacklist_state":
      return action("Cleared") as T;
    case "get_auto_repair":
      return state.auto_repair as T;
    case "copy_text":
      try {
        await navigator.clipboard.writeText(String(args[0] ?? ""));
        return { ok: true, message: "Copied to clipboard." } as T;
      } catch {
        return { ok: true, message: "Clipboard unavailable in preview." } as T;
      }
    case "open_external_url":
      window.open(String(args[0] ?? "https://github.com/limoonsdev"), "_blank", "noopener,noreferrer");
      return { ok: true, message: "" } as T;
    case "open_logs_folder":
      return { ok: true, message: "Opened the data folder (preview)." } as T;
    default:
      if (actionTimer) clearTimeout(actionTimer);
      return { ok: true, message: `${method} completed (preview).` } as T;
  }
}
