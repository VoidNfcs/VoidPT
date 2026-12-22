<p align="center">
  <img src="assets/logo.png" width="104" alt="VoidPT logo" />
</p>

<h1 align="center">VoidPT</h1>

<p align="center">
  <strong>Unlimited OpenCode sessions. One polished terminal control center.</strong>
</p>

<p align="center">
  <a href="https://github.com/limoonsdev"><img src="https://img.shields.io/badge/Version-v4.0-22c55e?style=for-the-badge&logo=semver" alt="Version v4.0" /></a>
  <a href="https://github.com/limoonsdev"><img src="https://img.shields.io/badge/Built%20by-limoonsdev-22d3ee?style=for-the-badge&logo=github" alt="Built by limoonsdev" /></a>
  <a href="https://github.com/ShadowySphinX"><img src="https://img.shields.io/badge/Original-Avatar%20%28ShadowySphinX%29-22d3ee?style=for-the-badge&logo=github" alt="Original by Avatar (ShadowySphinX)" /></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge" alt="MIT license" /></a>
</p>

<p align="center">
  <a href="https://github.com/l1m00ns/OpenCode-Unlimited/releases"><img src="https://img.shields.io/badge/Build-VoidPT.exe-6366f1?style=for-the-badge&logo=windows&logoColor=white" alt="Build VoidPT.exe" /></a>
  <a href="https://github.com/l1m00ns/OpenCode-Unlimited/releases"><img src="https://img.shields.io/badge/Release-v4.0.0-22c55e?style=for-the-badge&logo=github" alt="Release v4.0.0" /></a>
</p>

> **Keep the credits.** UI, packaging and desktop shell by
> [limoonsdev](https://github.com/limoonsdev). The original Opencode Unlimited
> architecture is by [Avatar (ShadowySphinX)](https://github.com/ShadowySphinX)
> and remains MIT licensed. VoidPT is a rebranded build that preserves these credits.

A desktop control center that keeps **OpenCode Desktop** and **OpenCode CLI** working past the free-tier limit. It rotates the egress identity, repairs dropped routes, and resumes the running session automatically.

<p align="center">
  <img src="assets/ui-preview.png" alt="VoidPT v4.0 control center" />
</p>

The v4.0 interface wraps the proven VoidPT engine in a modern Next.js dashboard: a custom frameless window, a live health readout, one-click routing changes, worker controls, log tailing, and a guided **Get Started** flow that installs anything missing on the PC.

OpenCode's free-tier limits are applied to the inbound public IP address (`/64` prefix on IPv6, `/32` on IPv4). The rotator changes that address and clears the matching client-side lockout.

This tool monitors OpenCode logs for quota and rate-limit errors, cycles the active identity (fresh IPv6 `/64`, Tor circuit, or proxy pool node), and tries to continue the running session without starting a new chat.

---

## Table of Contents
1. [What's New in v4.0](#whats-new-in-v40)
2. [What's New in v3.0](#whats-new-in-v30)
3. [Prerequisites & Downloads](#prerequisites--downloads-what-you-need)
4. [Quick Start (Windows)](#quick-start-windows)
5. [Terminal Control Center (CLI + TUI)](#terminal-control-center-cli--tui)
6. [Recommended Settings for Every Method](#recommended-settings-for-every-method)
7. [How Limit Reset Works on Existing Chats](#how-limit-reset-works-on-existing-chats)
8. [Troubleshooting Playbook ("What to do when something happens")](#troubleshooting-playbook-what-to-do-when-something-happens)
9. [Routing Architecture](#routing-architecture)
10. [Linux Setup (Headless & VPS)](#linux-setup-headless--vps)
11. [Building from Source](#building-from-source)

---

## What's New in v4.0

* **New desktop interface (Next.js 15 + React 19):**
  * Frameless, dark, rounded window with a custom titlebar, native drag, snap-layout support, double-click maximize, edge resizing and win11 rounded corners.
  * Seven organized screens: **Overview**, **Routing & egress**, **Protection**, **Diagnostics**, **Live logs**, **Setup & maintenance**, and **About**.
  * Live health banner, identity cards, rotation history, edge pool status, chain checks, and a real-time log tail with per-component tabs.
* **Guided onboarding:** the **Get Started** flow detects what is installed and can automatically deploy the desktop runtime, install the OpenCode CLI (official installer), install Cloudflare WARP (winget), and wire the workers, PATH shims and desktop proxy. Completion is remembered, and the same steps are available any time under **Setup & maintenance**.
* **Single branded executable:** `build_exe.ps1` compiles the Next.js export into `web/out`, then packs the UI, Python backend and worker scripts into **`VoidPT.exe`** with the branded icon and version metadata.
* **Terminal control center (CLI + TUI):** `src/ouc_cli.py` exposes the same control center from a terminal - either as a full-screen ANSI dashboard or as scriptable subcommands with `--json` output. It reuses the `AvatarControlApi` backend and needs no pywebview, Node.js or psutil. The Windows installer adds the `VoidPT` command; `build_cli.ps1` packages it as a standalone `VoidPT.exe`.
* **Background daemon (CLI/TUI only):** run `VoidPT background` to keep the auto-repair watcher alive as a headless daemon, then use `VoidPT background status|stop` or the **Protection** page in the TUI. No tray icon or web dashboard is used.
* **Window controls backed by Win32:** the in-app titlebar drives minimize, maximize/restore, close and native drag; the frameless window keeps a proper resize border and monitor-aware maximize bounds.
* **State calls are non-blocking:** Tor status uses a stale-while-revalidate cache, so the dashboard stays responsive even when Tor is stopped.
* **Preserved engine:** WARP `/64` rotation, Tor circuits, custom proxy pools, clean endpoints, strict mode, kill switch, auto-repair, auto-resume, Desktop proxy wiring, logs and diagnostics all continue to work as before.

---

## What's New in v3.0

* **Long responses survive flaky edges (Windows):**
  * Fixed a relay bug where the proxy's buffered header reader could swallow the first TLS bytes after `CONNECT`, leaving the tunnel waiting for a response that had already arrived.
  * The relay is now unbuffered, enables `TCP_NODELAY` and TCP keepalive on both sockets, and drains the client briefly when the upstream sends FIN. Windows closes with FIN instead of turning a completed response into an `ECONNRESET`.
  * Mid-stream resets are recorded as `stream_reset` and counted separately from connection failures when the client was still waiting for data. A response that already completed before the server sent RST is not counted. The Proxy tab and health panel now distinguish "the route never came up" from "a live stream was cut".
  * A pinned Cloudflare edge that cuts two live streams within five minutes is retired for new connections. Existing streams are left alone.
  * If WARP reconnects with a new local IPv6 while a request is connecting, the proxy detects the stale bind (`WinError 10049` / `EADDRNOTAVAIL`) and retries once with the fresh address instead of failing every edge.
  * WARP tunnel repair is deferred while another proxy tunnel is active, so a repair cannot kill a response that is still generating. The failed request gets one quick retry first.
* **Connection Recovery & Diagnostics:**
  * The local proxy fails over to another Cloudflare edge instead of stalling on one dead address.
  * A dropped WARP tunnel or proxy route is recorded, repaired, and surfaced in the dashboard instead of returning an empty `503`.
  * **Auto-Repair** is on by default and only performs safe actions: start or restart a stopped proxy, reconnect WARP, repair the tunnel, or re-roll the edge. It never changes the selected mode, clears chats, restarts OpenCode, or deletes the WARP registration, and it respects workers you deliberately disabled.
  * The **Proxy** log tab shows edge failover, `stream_reset`, direct fallback, and tunnel repair events.
  * A local `EPIPE: broken pipe` from OpenCode's own console pipe is no longer reported as an upstream network error.
  * Standard mode still permits a direct fallback so OpenCode stays usable; the health panel labels it **Using a direct connection** and offers a one-click repair. This now also applies to `opencode.ai` traffic in TUN mode, which previously changed the route without recording it.
* **Honest IP rotation (new):**
  * A hop only counts when the **public** IPv6 address changes. The WARP adapter keeps its old IPv6 when the tunnel stops carrying traffic, so the old check could report a successful rotation while requests were really leaving over IPv4. Users then saw "rotated" followed by the same free-limit error, which looks like the method was patched.
  * `hop_once` checks that WARP is connected before rotating, and a hop that cannot be confirmed waits 10 minutes instead of reconnecting the tunnel every 75 seconds.
  * If two confirmed new IPv6 addresses still hit the free wall, the allowance is not following the IP. Auto-fix keeps rotating on the normal cooldown and auto-continues the chat after each fresh address instead of pausing until 00:00 UTC. Press **Try now** to force another address immediately.
* **WARP Keeper Stability:**
  * A connected tunnel is left alone unless the selected WARP scope changed; the keeper repairs disconnected or error states.
  * Routine repairs renew the WireGuard session keys instead of deleting the device registration.
  * In-flight `Connecting` / `Reconnecting` states get a longer grace period before a repair starts.
  * Non-destructive key rotation (`tunnel rotate-keys`) is used for quota rotation.
* **Linux Lane Fixed:**
  * Linux now runs the same hardened Python HTTP CONNECT proxy as Windows, on an ephemeral loopback port. Bun/OpenCode ignores `socks5://` proxy variables, so pointing `HTTPS_PROXY` at WARP's SOCKS listener was never enough.
  * The installer deploys `ouc_common.py`, `zen_proxy.py`, `proxy_chain.py`, and `tor_manager.py` to `$DEST/python`, and `zen-lane.sh` wires the launched OpenCode process to that proxy. There is no dead `41987` fallback on Linux.
  * Isolated proxy mode remains the installer default. `OUC_WARP_MODE=warp` is the explicit opt-in for full TUN.
  * Rotation pauses the keeper with a pause file plus a service stop/start, so a keeper tick cannot reconnect WARP underneath a rotation.
  * `VoidPT-doctor` now checks the Python proxy modules, WARP port `40000`, resolved iptables paths, both services, the shim, and stale pause files.
* **Install/Repair on non-English Windows:**
  * The `.cmd` shims are written as UTF-8 with `chcp 65001` when the Windows profile path contains non-ASCII characters. Previously the app stopped with `UnicodeEncodeError: 'ascii' codec can't encode characters ...` on those systems.
  * ASCII-only paths keep the previous plain shims and do not touch the console code page.
* **Existing Chat Auto-Unlock & History Preservation:**
  * Removes client-side rate limit lockouts (`free-limit`, `go-upsell`) from `%APPDATA%\ai.opencode.desktop\drafts.sqlite` after a successful rotation.
  * Leaves the chat history and session tables untouched.
  * Reloads the Desktop window and sends `continue` when the window can be focused safely; otherwise it falls back to a CLI resume.
* **Detached Desktop Launching:**
  * OpenCode Desktop now launches as an independent detached process (`os.startfile`), so it stays open even if the launcher or terminal is closed.

---

## Prerequisites & Downloads (What You Need)

The v4.0 **Get Started** flow can install the first two items for you. Install them manually only if automatic setup is blocked by policy, an offline network, or a missing `winget`.

| Component | Purpose | Requirement | Official Link |
| :--- | :--- | :---: | :--- |
| **OpenCode (Desktop or CLI)** | The AI coding assistant | **Required** (auto-install supported) | [Download OpenCode](https://opencode.ai/) or [GitHub Releases](https://github.com/opencode-ai/opencode) |
| **Cloudflare WARP** | Egress IPv6 `/64` provider | **Required** for WARP modes (auto-install supported) | [Download Cloudflare WARP (1.1.1.1)](https://one.one.one.one/) |
| **Microsoft WebView2 Runtime** | Powers the modern dashboard UI | **Pre-installed** on Win 10/11 | [WebView2 Evergreen Bootstrapper](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) |
| **Python 3.10+** | Only needed if running from source | Optional (binary is standalone) | [Download Python](https://www.python.org/downloads/) |
| **Node.js 20+** | Only needed to rebuild the interface | Optional (binary is standalone) | [Download Node.js](https://nodejs.org/) |
| **Tor Expert Bundle** | Decentralized IP circuit rotation | Optional (for Tor mode) | [Tor Project Downloads](https://www.torproject.org/download/tor/) *(or use in-app 1-click download)* |
| **xdotool** | Linux window focus & reload | Optional (Linux GUI users) | `sudo apt install xdotool` / `sudo dnf install xdotool` |

---

## Quick Start (Windows)

> You do **not** need Python or Node.js to run the released app. Everything is bundled into one standalone executable.

1. **Download & Run:**
   * Build **`VoidPT.exe`** with `powershell -ExecutionPolicy Bypass -File .\build_cli.ps1`, or run `python src\ouc_cli.py` from the repository.
   * Optional integrity check: SHA-256 `418E0D1866B48CA1FE224263585398B226821D0302A581B8EF6F9484F635EF13`.
   * Double-click to launch the control center.
2. **Get started:**
   * On first launch, press **Get started**. The app checks for OpenCode, Cloudflare WARP, the desktop runtime, and the protection services, and installs or deploys whatever is missing.
   * Choose **Skip setup** to go straight to the dashboard and install items later from **Setup & maintenance**.
3. **Verify Protection Controls (left panel):**
   * Ensure these switches are **ON** (they are on by default):
     * **WARP Keeper:** ON
     * **Zen Guard:** ON
     * **OpenCode Desktop proxy:** ON
     * **Auto-resume on bypass:** ON (continues the session after a rotation)
4. **Use OpenCode Normally:**
   * Open OpenCode Desktop or run `opencode` in your command prompt/terminal.
   * Work normally. When you hit a free-tier rate limit, the app rotates the egress address and tries to resume the session, which avoids waiting for the quota timer.

---

## Background Daemon (CLI/TUI only)

VoidPT can keep its auto-repair watcher alive in the background without a GUI, tray icon or web server. Everything is controlled from the CLI/TUI.

* **What it does:** runs the headless `AvatarControlApi` auto-repair loop (watches the route and repairs it when it drops) as a detached process. No window, no browser, no dashboard.
* **Logon auto-start:** `autostart on` (or **Install / repair all**) registers `VoidPT-App` alongside the Keeper and Guard tasks, so the daemon starts with Windows.
* **Start / stop manually:**

```powershell
VoidPT background                 # start the headless daemon (detached)
VoidPT background status          # show PID / heartbeat / repair state
VoidPT background stop            # graceful shutdown
VoidPT background run             # run in the foreground (for task schedulers/debug)
```

* **TUI:** open the **Protection** page and toggle **Background daemon** (or run the commands above).
* Background daemon logs live in `%LOCALAPPDATA%\VoidPT\background.log`; runtime state (`pid`, `heartbeat_at`, `repair_status`) is in `background.json` next to it.

---

## Terminal Control Center (CLI + TUI)

The CLI is a first-class companion to the desktop window. It drives the exact same backend controller (`AvatarControlApi`) and speaks plain text, ANSI color, and JSON.

### Launching it

| How you run it | Command |
| :--- | :--- |
| Installed Windows command (added by `install.ps1`) | `VoidPT` |
| From the repository (no install needed) | `python src\ouc_cli.py` |
| Standalone console executable (`build_cli.ps1`) | `VoidPT.exe` |
| Optional desktop executable | `VoidPT-Desktop.exe --cli [command]` or `VoidPT-Desktop.exe --tui` |

Run with no arguments in an interactive terminal to open the dashboard. When stdin/stdout is redirected (pipes, CI, scripts) it prints the status report instead, so `VoidPT > status.txt` never hangs waiting for keys.

### Interactive dashboard (TUI)

```
┌ Overview ┬ Routing ┬ Protection ┬ Diagnostics ┬ Logs ┬ Setup ┐
│ health · identity · routing facts · quick actions           │
└──────────────────────────────────────────────────────────────┘
```

* **Pages:** `Overview`, `Routing`, `Protection`, `Diagnostics`, `Logs`, `Setup` — switch with `Tab` / `Shift+Tab`, number keys `1`–`6`, or `←` / `→` on the tab strip.
* **Move:** `↑`/`↓` or `j`/`k`, `PgUp`/`PgDn`, `Home`/`End`.
* **Run the selected row:** `Enter`. Prompts, confirmations and long output open modal dialogs / a scrollable pager.
* **Global keys:** `r` refresh now, `h` rotate identity (hop), `f` fix everything, `?` help, `Esc` back, `q` or `Ctrl+C` quit.
* **Logs page:** `1`–`4` or `←`/`→` pick guard/keeper/opencode/proxy, `↑`/`↓`/`PgUp`/`Home` scroll back, `End` (or `g`/`G`) jump to live tail.
* **Modals:** prompt = type + `Enter` (`Ctrl+U` clears, `Esc` cancels); confirm = `Y`/`Enter` or `N`/`Esc`; pager/help = `↑`/`↓`/`PgUp`/`PgDn`/`Home`/`End`, close with `Esc`/`Enter`.

Use `--no-color` for a plain monochrome dashboard and `--page routing` (or any page name) to open directly on a tab.

### Scriptable subcommands

```text
VoidPT status                  health, connection, protection, rotation report
VoidPT status --json           full machine-readable state (exit 1 when unhealthy)
VoidPT status --wait 5         wait up to 5s for pending probes before printing
VoidPT status --no-color       plain text for logs and tickets
VoidPT watch -i 2              live plain-text status refresh (no full screen)
VoidPT hop                     rotate the egress identity now (alias: rotate)
VoidPT mode warp|tor|custom|clean
VoidPT mode custom --proxy 127.0.0.1:7890,10.0.0.2:1080 --type http
VoidPT scope tun|isolated      set the WARP scope
VoidPT warp status|connect|disconnect|repair
VoidPT tor status|on|off|rotate
VoidPT proxy status|rotate|set <addresses> [--type socks5|http]
VoidPT endpoint list|test|apply <endpoint>|reset|heal
VoidPT edge status|reroll|pin <edge>|pool
VoidPT fix                     run every recommended fix
VoidPT fix connect_warp        run one specific fix id
VoidPT worker keeper|guard on|off
VoidPT workers-restart
VoidPT autostart on|off
VoidPT firewall on|off
VoidPT strict on|off
VoidPT auto-resume on|off
VoidPT auto-repair on|off
VoidPT desktop-proxy on|off
VoidPT service restart
VoidPT launch desktop|cli
VoidPT background [start|stop|status|run]
VoidPT deep-reset [-y]        clear caches + client lockouts, then rotate
VoidPT clear-blacklist
VoidPT setup [core|opencode|warp|configure]
VoidPT install                install or repair the full runtime (alias: repair)
VoidPT uninstall -y
VoidPT logs [guard|keeper|opencode|proxy|all] [-n 80] [-f]
VoidPT doctor                full WARP/keeper/guard/shim health check
VoidPT about                 credits and quick reference
VoidPT version
```

* `--json` works on every action and prints the raw result object (`action` results include `ok`, `message`, and any extras such as `fixed`/`remaining`).
* Colour is enabled only on a TTY; `--no-color`, `NO_COLOR=1`, or `TERM=dumb` disables ANSI styling.
* Exit codes: `0` success / healthy, `1` failed action or unhealthy `status`, `2` usage error or non-interactive `tui` request.
* Destructive actions (`deep-reset`, `uninstall`) ask for confirmation; pass `-y`/`--yes` to skip the prompt, and they refuse to run without a terminal unless `-y` is given.

### Building the standalone CLI executable

```powershell
powershell -ExecutionPolicy Bypass -File .\build_cli.ps1
```

This produces `VoidPT.exe` in the project root (and refreshes the installed copy's `bin\` folder when `%LOCALAPPDATA%\VoidPT` exists). It is a console build with no webview, Node.js or Next.js dependency; the optional desktop `VoidPT-Desktop.exe` also keeps working with the new `--cli` / `--tui` flags.

---

## Recommended Settings for Every Method

Select the method that best matches your network environment:

### Method 1: Cloudflare WARP (Default)
* **Best for:** General use with IPv6 `/64` rotation.
* **Recommended Settings:**
  * **Scope (Windows):** `Full System TUN` (keeps the WARP adapter active; recommended if App-Only mode shows no adapter).
  * **Scope (Linux / VPS):** `App Only (Isolated)` on port `40000` (leaves the system's normal routing and SSH access in place).
  * **Protocol:** `WireGuard` (MASQUE uses UDP 443, which some ISPs throttle or block).
  * **Switches:** Turn ON **WARP Keeper**, **Zen Guard**, **Auto-Resume**, and **Auto-Repair**.
  * **Strict mode:** Leave it OFF for normal use. It is only for users who prefer a failed request over a direct fallback.

### Method 2: Clean WireGuard Endpoints (Best for ISP Throttling / Restricted Countries)
* **Best for:** Users in Russia, Iran, China, or university/corporate networks where Cloudflare's default Anycast IPs are throttled or blocked (`CF_HAPPY_EYEBALLS_MITM_FAILURE`).
* **Recommended Settings:**
  1. Open the dashboard and click the **Clean Endpoint** tab.
  2. Click **Ping Test** (benchmarks the built-in Anycast endpoint list).
  3. Select the node with the lowest ping (e.g. `162.159.192.1:2408` or port `500` / `4500`).
  4. Click **Apply Endpoint**. WireGuard connects to the selected endpoint.

### Method 3: Tor Network (Best for Strict Censorship & Maximum Privacy)
* **Best for:** Users whose networks completely block UDP / WireGuard traffic, or who require decentralized exit nodes.
* **Recommended Settings:**
  1. Click the **Tor Network** tab on the dashboard.
  2. Click **Start Tor Daemon** (launches an isolated portable Tor daemon on `127.0.0.1:9050` with control port `9051`).
  3. If you already run **Tor Browser**, the app automatically hooks into port `9150`.
  4. On rate limits, a `SIGNAL NEWNYM` command requests a new circuit and waits for a different IPv4 exit address.

### Method 4: Custom Proxy Pool (Clash / V2Ray / Xray / sing-box / Residential)
* **Best for:** Users with established proxy subscriptions or local proxy clients.
* **Recommended Settings:**
  1. Click the **Custom Proxy** tab.
  2. Paste your local proxy address (e.g. `127.0.0.1:7890` or `127.0.0.1:10808`).
  3. Format supported: Single address or multi-line pool (separated by newlines, commas, or semicolons).
  4. Choose protocol: **SOCKS5** or **HTTP**.
  5. On a rate limit, the guard switches to the next pool node and verifies its exit IP before reporting success.

---

## How Limit Reset Works on Existing Chats

A common concern is whether rotating limits requires starting a brand-new chat. It does not. The reset clears the lockout and continues the existing chat.

```
[ User Active Chat / Session ]
           |
           v
+------------------------------------+
| Layer 1: Client SQLite Lock        |  -> %APPDATA%\ai.opencode.desktop\drafts.sqlite
|        ('free-limit' key)          |     disables the input bar and shows the upsell banner
+------------------+-----------------+
                   | purged by Zen Guard / Deep Reset
                   v
+------------------------------------+
| Layer 2: Upstream Cloudflare       |  -> evaluated per egress IP (CF-Connecting-IP)
|        Server Rate Limit           |     applies to the egress IP, not the conversation ID
+------------------------------------+
```

1. **Server-Side Quota (IP-Based):** OpenCode's backend applies free-tier limits to the incoming public IP address, and the allowance is shared across the free models. Rotating the IPv6 `/64` presents a different address, which is the behavior the rotator relies on. The check now uses the address seen from outside, not the local WARP adapter. If WARP cannot carry IPv6, requests leave over IPv4 or a direct route and no amount of `/64` rotation changes the server-side bucket. The dashboard reports that case instead of claiming success.
2. **Client-Side Lockout Removal:** When OpenCode Desktop hits a rate limit, the local Electron app writes a lockout timestamp into `%APPDATA%\ai.opencode.desktop\drafts.sqlite` (`state` table). Zen Guard deletes this key (`DELETE FROM state WHERE key IN ('free-limit', 'go-upsell')`).
3. **History Preservation:** The reset only touches those lockout keys. Chat history, system prompts, code blocks, and context in the `document` and `session_v2` tables are left unchanged.
4. **Window Reload & Resume:** The app reloads OpenCode Desktop, which refreshes the view and clears the banner, then sends `continue{ENTER}`. If the window cannot be focused safely, it falls back to a CLI resume.

---

## Troubleshooting Playbook ("What to do when something happens")

### 1. What to do when you hit a rate limit wall
* **Automatic Behavior:** With Zen Guard and Auto-Resume on, the guard rotates the egress address, clears the client lockout, and attempts to resume the session. A rotation usually completes within a minute.
* **If the limit comes back on a confirmed new address:** the free allowance is not following your IP. After two confirmed new IPv6 addresses, auto-fix keeps rotating on the normal cooldown and automatically sends `continue` to the chat after each fresh address instead of pausing until 00:00 UTC. You can still use another provider (`/connect`), subscribe to OpenCode Go, or press **Try now** to force another address immediately.
* **Manual Override:** To rotate now, click the hop button on the dashboard. Its label follows the active mode: **Rotate /64 Now (Hop)** for WARP, **Rotate Circuit (Hop)** for Tor, and **Rotate Proxy (Hop)** for a custom pool.

### 2. What to do if OpenCode shows "You've reached your free usage limit" banner in an existing chat
* **Cause:** The client-side Electron app is still holding the lockout timestamp in `drafts.sqlite`.
* **Fix:** Click **Deep Reset** on the dashboard, or press `Ctrl+R` in OpenCode Desktop. This usually clears the banner and unlocks the input bar.

### 3. What to do if you get `Connection lost while reading the response: ECONNRESET`
* **What it means:** OpenCode had already received part of a response when the TCP stream ended abruptly. Common causes are a Cloudflare edge recycling a long-lived connection, an ISP or WARP path reset, or the provider closing an idle stream. It is not automatically a quota error, and it does not prove that WARP is down.
* **What v3.0 changed:**
  1. The proxy no longer buffers bytes past the `CONNECT` header. That bug could leave the TLS tunnel half-open until the client timed out or reset.
  2. Both sockets use TCP keepalive and `TCP_NODELAY`, and the proxy drains the client briefly when the upstream sends FIN. This makes Windows close with FIN instead of RST.
  3. A reset after response bytes started, while the client was still waiting for data, is logged as `stream_reset` (not `reset`) and counted in `stream_resets_5m`. A completed response that ends with a server RST after the client closed is not counted.
  4. If the same pinned edge cuts two live streams within five minutes, new connections move to another edge. The current stream is not force-killed.
  5. Tunnel repair waits while another proxy tunnel is active, so a repair cannot tear down a response that is still generating.
* **If it keeps happening:**
  1. Open the **Proxy** tab. `stream_reset` lines on different edges point at the provider or the local network; repeated lines on one edge are what the reroll handles.
  2. Press **Rotate route** (or **Re-roll**) to move to a fresh exit. In Tor mode, restart the circuit instead.
  3. Keep **Auto-Repair** on. It retires a repeatedly failing edge without changing your selected mode.
  4. Do not delete the WARP registration for this error. If WARP itself is disconnected, use **Fix WARP (Reset Keys)**.
  5. If you use Full TUN, make sure no third-party VPN is bound to the same Wintun adapter. If you use App-Only mode, confirm `127.0.0.1:40000` is listening.
* **Honest limit:** a single reset can still come from the provider side. v3.0 makes it visible and recovers the route; it cannot make a remote server keep a stream open indefinitely.

### 3.1 What to do if OpenCode returns `503 Service Unavailable`
* **Cause:** The selected Cloudflare edge or WARP tunnel stopped answering. A stale edge, ISP UDP drop, or a proxy that is not running can all produce a 503.
* **Fix:**
  1. Open the **Proxy** log tab and check the last event.
  2. Press **Fix WARP (Reset Keys)** if the tunnel is down, or **Re-roll** if only the edge is failing.
  3. Leave **Auto-Repair** on. It retries safe fixes with cooldowns instead of looping.
  4. If the health panel says **Using a direct connection**, the app kept OpenCode online through a fallback; press **Repair route** to put it back on your selected egress.

### 4. What to do if WARP keeps reconnecting or looping (`Connecting...`)
* **Cause:** ISP UDP packet drops or corrupt local WireGuard keys.
* **Fix:**
  1. Click **Fix WARP (Reset Keys)** on the dashboard. This rotates cryptographic keys without deleting your device identity.
  2. Switch to the **Clean Endpoint** tab, run a **Ping Test**, and click **Apply Endpoint** to bind to a reliable IP/port (e.g. port `2408` or `500`).

### 5. What to do if WARP shows "Network: unstable"
* **Notice:** Cloudflare WARP can report `Network: unstable` when latency is high or during initial packet bursts. It does not necessarily mean your internet is down.
* In v3.0, the app treats "unstable" as healthy traffic. Do not disconnect or delete your registration.

### 6. What to do if you get `CF_HAPPY_EYEBALLS_MITM_FAILURE`
* **Cause:** MASQUE protocol (UDP 443) blocked by ISP or stale Anycast routing.
* **Fix:** Click **Fix WARP (Reset Keys)** on the dashboard. The app automatically locks the tunnel into WireGuard mode, which bypasses MASQUE MITM checks.

### 7. What to do if port 42914 or 41987 is already in use
* **Cause:** OpenCode's managed service (42914) or this proxy (41987) did not release its socket, usually after a forced shutdown.
* **Fix:** Click **Fix Port Conflict** on the dashboard. The app stops and restarts the OpenCode service through its own CLI, then re-wires and verifies the local proxy.

### 8. Windows SmartScreen or antivirus warning
* **Cause:** PyInstaller one-file executables are occasionally flagged by heuristics or reputation checks. This is more common for unsigned binaries.
* **What the build does:** The build uses `--noupx` and embeds a version resource to reduce avoidable heuristic triggers.
* **Options:** Build from source, verify the downloaded file's SHA-256 hash, or sign the executable with your own code-signing certificate (`OUC_SIGN_PFX` + `OUC_SIGN_PASSWORD`, or `OUC_SIGN_THUMBPRINT`). A trusted signature is the reliable way to clear SmartScreen reputation warnings.

---

## Routing Architecture

```
[ OpenCode Desktop / CLI ]
            |
            v  HTTP / HTTPS via service.json
[ 127.0.0.1:41987  Zen Proxy (TCP keepalive, edge failover) ]
            |
   +--------+------------------------------------------------------+
   | Active egress mode                                            |
   +--------+------------------------------------------------------+
            |
            +-- [1] WARP Full TUN      -> Wintun adapter -> system-wide Cloudflare VPN
            +-- [2] WARP Isolated      -> 127.0.0.1:40000 SOCKS5 -> Cloudflare edge / fresh /64
            +-- [3] Clean Endpoint     -> clean WireGuard IP:2408 -> selected Anycast edge
            +-- [4] Tor Network        -> 127.0.0.1:9050 / 9150 -> 3-hop circuit / fresh IPv4
            +-- [5] Custom Proxy Pool  -> node #1 -> node #2 -> ... -> verified upstream
```

On Linux the lane starts this same proxy on an ephemeral loopback port and exports it only to the launched OpenCode process. Port `41987` is the Windows service proxy.

---

## Linux Setup (Headless & VPS)

Run the automated one-shot installer:
```bash
bash install.sh
```

* **Compatibility:** Debian, Ubuntu, Fedora, Arch Linux, NixOS, and openSUSE.
* **Where things go:** state and workers live in `${XDG_DATA_HOME:-$HOME/.local/share}/VoidPT`; the `opencode` shim goes to `${XDG_BIN_HOME:-$HOME/.local/bin}`. The installer deploys the lane proxy modules to `$DEST/python`.
* **Lane proxy:** `zen-lane.sh` starts `zen_proxy.py` on an ephemeral loopback port and exports `HTTP_PROXY`, `HTTPS_PROXY`, and `ALL_PROXY` to it for the launched OpenCode process. This is required because Bun/OpenCode ignores `socks5://` proxy variables. The lane fails closed if the proxy cannot start; it does not fall back to a dead `41987`.
* **WARP mode:** the installer pins both units to `OUC_WARP_MODE=proxy`, WARP's isolated SOCKS listener on `127.0.0.1:40000`. This keeps SSH and normal host routing intact. Full TUN is an explicit opt-in: set `OUC_WARP_MODE=warp` in the keeper and guard units, then restart them.
* **Systemd Daemons:** Installs `VoidPT-keeper.service` (root) and `VoidPT-guard.service` (user). The installer enables lingering where possible so the user guard survives logout on a headless VPS.
* **Cloud VPS Safe:** Adds firewall rules that allow SSH (port 22 and custom ports) and keeps WARP in isolated proxy mode so the system's normal routing stays in place.
* **Sudoers:** only the exact commands used by the workers are passwordless: `warp-cli`, `systemctl stop/start VoidPT-keeper`, and the resolved `iptables` / `ip6tables` list checks. The guard never falls back to interactive `sudo`, which would hang without a TTY.
* **Rotation:** the guard writes `$DEST/keeper.pause`, stops the keeper, rotates, then removes the pause file and starts the keeper. A keeper tick cannot reconnect WARP in the middle of a rotation.
* **Existing Chat Unlock:** Clears the lockout keys from `~/.config/ai.opencode.desktop/drafts.sqlite` and runs `nohup opencode run --continue "continue" &` after a successful rotation.

### If something fails on Linux
* Run `VoidPT-doctor`. It checks the lane proxy import from `$DEST/python`, WARP port `40000`, the kill-switch (TUN only), both services, the shim, and stale pause files.
* `WARP proxy port 40000 is not listening` → restart the keeper: `sudo systemctl restart VoidPT-keeper`.
* `Linux lane proxy missing` → rerun `bash install.sh`; the Python modules were not deployed.
* A stuck `$DEST/keeper.pause` after a killed rotation → remove it, then restart the keeper. The doctor warns about this file.
* Do not point OpenCode directly at `socks5://127.0.0.1:40000`. Use the `opencode` shim; it starts the HTTP CONNECT proxy that Bun actually honors.

---

## Building from Source

Requirements: Python 3.10+, Node.js 20+, and the packages in `requirements.txt`.

```powershell
cd OpenCodeBypassV2
python -m pip install -r requirements.txt
cd web
npm ci
cd ..
```

To compile the standalone Windows executable:
```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

To compile the standalone terminal control center (no Node.js or webview needed):
```powershell
powershell -ExecutionPolicy Bypass -File .\build_cli.ps1
```

The `build_exe.ps1` script builds the Next.js interface into `web/out`, embeds it together with the Python backend and worker scripts, adds the branded `voidpt.ico` icon and 4.0.0 version metadata, and publishes **`VoidPT-Desktop.exe`** to the project root (plus the installed copy when `%LOCALAPPDATA%\VoidPT` exists). Re-run it with `-SkipWeb` to repackage an existing `web/out` without rebuilding the interface. `build_cli.ps1` packages `src/ouc_cli.py`, the backend and worker scripts into the console executable **`VoidPT.exe`** (use `-SkipPublish` to keep it in the staging folder only).

The build disables UPX and uses a retrying file swap so an open executable produces a clear error instead of a Windows `WinError 5`. To sign the result, set `OUC_SIGN_PFX` and `OUC_SIGN_PASSWORD` (or `OUC_SIGN_THUMBPRINT`) before building; `signtool.exe` must be on `PATH`.

> `build_multi_exe.ps1` is the legacy packaging script and is kept only for reference. Use `build_exe.ps1` for the optional v4.0 desktop interface.

---

## Author & Credits

- **v4.0 interface, packaging and branding:** [limoonsdev](https://github.com/limoonsdev).
- **Original project, engine and architecture:** **[Avatar (ShadowySphinX)](https://github.com/ShadowySphinX)** — [Opencode-Unlimited-Limit-Bypass](https://github.com/ShadowySphinX/Opencode-Unlimited-Limit-Bypass-).
- This build preserves the original author's MIT copyright notice and credits them in the app's **About** screen. The original project asks users not to rebrand and launch it as their own; this interface is an explicit, credited derivative.

---

## License

MIT License. Copyright (c) 2026 Avatar (ShadowySphinX). v4.0 interface additions copyright (c) 2026 limoonsdev.
