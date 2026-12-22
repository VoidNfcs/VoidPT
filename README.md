<p align="center">
  <img src="assets/logo.png" width="104" alt="VoidPT logo" />
</p>

<h1 align="center">VoidPT</h1>

<p align="center">
  <strong>Unlimited OpenCode sessions. One polished terminal control center.</strong>
</p>

<p align="center">
  <a href="https://github.com/VoidNfcs/VoidPT"><img src="https://img.shields.io/badge/Version-v4.0-22c55e?style=for-the-badge&logo=semver" alt="Version v4.0" /></a>
  <a href="https://github.com/limoonsdev"><img src="https://img.shields.io/badge/Built%20by-limoonsdev-22d3ee?style=for-the-badge&logo=github" alt="Built by limoonsdev" /></a>
  <a href="https://github.com/ShadowySphinX"><img src="https://img.shields.io/badge/Original-Avatar%20%28ShadowySphinX%29-22d3ee?style=for-the-badge&logo=github" alt="Original by Avatar (ShadowySphinX)" /></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge" alt="MIT license" /></a>
</p>

<p align="center">
  <a href="https://github.com/VoidNfcs/VoidPT/releases/latest"><img src="https://img.shields.io/badge/Build-VoidPT.exe-6366f1?style=for-the-badge&logo=windows&logoColor=white" alt="Build VoidPT.exe" /></a>
  <a href="https://github.com/VoidNfcs/VoidPT/releases/tag/v4.0.0"><img src="https://img.shields.io/badge/Release-v4.0.0-22c55e?style=for-the-badge&logo=github" alt="Release v4.0.0" /></a>
</p>

> **Keep the credits.** Terminal interface, packaging and rebrand by
> [limoonsdev](https://github.com/limoonsdev). The original Opencode Unlimited
> architecture is by [Avatar (ShadowySphinX)](https://github.com/ShadowySphinX)
> and remains MIT licensed. VoidPT is a credited derivative.

VoidPT is a **terminal-only (CLI + TUI)** background guard that keeps OpenCode working past the free-tier limit. It rotates the egress identity, repairs dropped routes, and resumes the running session automatically. There is **no web dashboard, no browser UI, no tray icon, and no GUI runtime dependency** — everything is controlled from the terminal.

<p align="center">
  <img src="assets/tui-preview.png" alt="VoidPT TUI screenshot" />
</p>

OpenCode's free-tier limits are applied to the inbound public IP address (`/64` prefix on IPv6, `/32` on IPv4). The rotator changes that address and clears the matching client-side lockout.

This tool monitors OpenCode logs for quota and rate-limit errors, cycles the active identity (fresh IPv6 `/64`, Tor circuit, or proxy pool node), and tries to continue the running session without starting a new chat.

---

## Table of Contents
1. [Features](#features)
2. [Prerequisites & Downloads](#prerequisites--downloads)
3. [Quick Start (Windows)](#quick-start-windows)
4. [Background Daemon (CLI/TUI only)](#background-daemon-clitui-only)
5. [Terminal Control Center (CLI + TUI)](#terminal-control-center-cli--tui)
6. [Recommended Settings for Every Method](#recommended-settings-for-every-method)
7. [How Limit Reset Works on Existing Chats](#how-limit-reset-works-on-existing-chats)
8. [Troubleshooting Playbook](#troubleshooting-playbook)
9. [Routing Architecture](#routing-architecture)
10. [Linux Setup (Headless & VPS)](#linux-setup-headless--vps)
11. [Building from Source](#building-from-source)

---

## Features

* **Terminal control center (CLI + TUI):** `VoidPT` opens a full-screen ANSI TUI, or you can run scriptable subcommands with `--json` output. No browser, Electron, WebView2, Node.js, or Python GUI packages are needed.
* **Background daemon (CLI/TUI only):** `VoidPT background` keeps the auto-repair watcher alive as a headless daemon. Manage it with `VoidPT background status|stop|run` or from the TUI **Protection** page.
* **Free-wall auto-fix & auto-resume:** when the free limit returns, VoidPT keeps rotating on the normal cooldown and auto-continues the chat instead of pausing until 00:00 UTC.
* **Honest IP rotation:** a hop only counts when the public IPv6 address changes. Failed hops back off instead of reconnecting WARP every 75 seconds.
* **Auto-repair:** watches the route and safely starts/restarts workers, reconnects WARP, repairs the tunnel, or re-rolls the edge. It never changes your selected mode, clears chats, or deletes the WARP registration.
* **Multiple egress modes:** Cloudflare WARP `/64` rotation, clean WireGuard endpoints, Tor circuits, and custom SOCKS5/HTTP proxy pools.
* **Strict mode & firewall kill-switch:** optionally fail closed when the tunnel is unavailable.
* **Existing chat unlock:** clears client-side rate-limit lockout keys without touching chat history or sessions.
* **Cross-platform:** Windows installer plus a headless Linux/VPS setup script.

---

## Prerequisites & Downloads

| Component | Purpose | Requirement | Official Link |
| :--- | :--- | :---: | :--- |
| **OpenCode** | The AI coding assistant | **Required** | [Download OpenCode](https://opencode.ai/) |
| **Cloudflare WARP** | Egress IPv6 `/64` provider | **Required** for WARP modes | [Download Cloudflare WARP (1.1.1.1)](https://one.one.one.one/) |
| **Python 3.10+** | Only needed if running from source or building | Optional (binary is standalone) | [Download Python](https://www.python.org/downloads/) |
| **Tor Expert Bundle** | Decentralized IP circuit rotation | Optional (for Tor mode) | [Tor Project Downloads](https://www.torproject.org/download/tor/) |

> You do **not** need Node.js, a browser, WebView2, or any desktop UI runtime to run VoidPT.

---

## Quick Start (Windows)

> You do **not** need Python to run the released executable.

1. **Install or run:**
   * Run `install.bat` (or `powershell -ExecutionPolicy Bypass -File .\install.ps1`) to deploy scripts, shims, scheduled tasks, and PATH wiring.
   * Or build **`VoidPT.exe`** with `powershell -ExecutionPolicy Bypass -File .\build_cli.ps1`, or run `python src\ouc_cli.py` from the repository.
2. **Open the terminal control center:**
   * In a new terminal, run `VoidPT`.
   * Press `?` inside the TUI for key help, or run `VoidPT doctor` for a full health check.
3. **Verify protection controls:**
   * Ensure **WARP Keeper**, **Zen Guard**, **Auto-Resume**, and **Auto-Repair** are ON (they are on by default).
   * Use the TUI **Protection** page or commands such as `VoidPT worker keeper on`, `VoidPT auto-resume on`, and `VoidPT auto-repair on`.
4. **Use OpenCode normally:**
   * Run `opencode` in your terminal.
   * Work normally. When you hit a free-tier rate limit, VoidPT rotates the egress address and tries to resume the session, which avoids waiting for the quota timer.

---

## Background Daemon (CLI/TUI only)

VoidPT keeps its auto-repair watcher alive in the background without a GUI, tray icon, or web server. Everything is controlled from the CLI/TUI.

* **What it does:** runs the headless `AvatarControlApi` auto-repair loop (watches the route and repairs it when it drops) as a detached process. No window, no browser, no dashboard.
* **Logon auto-start:** `VoidPT autostart on` (or `VoidPT install`) registers `VoidPT-App` alongside the Keeper and Guard tasks, so the daemon starts with Windows.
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

VoidPT is terminal-first. The CLI drives the backend controller (`AvatarControlApi`) and speaks plain text, ANSI color, and JSON.

### Launching it

| How you run it | Command |
| :--- | :--- |
| Installed Windows command (added by `install.ps1`) | `VoidPT` |
| From the repository (no install needed) | `python src\ouc_cli.py` |
| Standalone console executable (`build_cli.ps1`) | `VoidPT.exe` |

Run with no arguments in an interactive terminal to open the TUI. When stdin/stdout is redirected (pipes, CI, scripts) it prints the status report instead, so `VoidPT > status.txt` never hangs waiting for keys.

### Interactive TUI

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

Use `--no-color` for a plain monochrome TUI and `--page routing` (or any page name) to open directly on a tab.

### Scriptable subcommands

```text
VoidPT tui                     open the interactive full-screen TUI
VoidPT status                  health, connection, protection, rotation report
VoidPT status --json           full machine-readable state (exit 1 when unhealthy)
VoidPT status --wait 5         wait up to 5s for pending probes before printing
VoidPT status --no-color       plain text for logs and tickets
VoidPT watch -i 2              live plain-text status refresh (no full screen)
VoidPT hop                     rotate the egress identity now (alias: rotate)
VoidPT mode warp|tor|custom|clean
VoidPT mode custom --proxy 127.0.0.1:7890 --type http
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
VoidPT service restart
VoidPT launch cli
VoidPT background [start|stop|status|run]
VoidPT deep-reset [-y]         clear caches + client lockouts, then rotate
VoidPT clear-blacklist
VoidPT setup [core|opencode|warp|configure]
VoidPT install                install or repair the full runtime (alias: repair)
VoidPT uninstall -y
VoidPT logs [guard|keeper|opencode|proxy|all] [-n 80] [-f]
VoidPT doctor                 full WARP/keeper/guard/shim health check
VoidPT about                  credits and quick reference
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

This produces `VoidPT.exe` in the project root (and refreshes the installed copy's `bin\` folder when `%LOCALAPPDATA%\VoidPT` exists). It is a console build with no browser, WebView2, Node.js, or GUI runtime dependency.

---

## Recommended Settings for Every Method

Select the method that best matches your network environment. All settings can be changed from the TUI **Routing** / **Protection** pages or with the CLI commands below.

### Method 1: Cloudflare WARP (Default)
* **Best for:** General use with IPv6 `/64` rotation.
* **Recommended settings:**
  * **Mode:** `VoidPT mode warp`
  * **Scope (Windows):** `VoidPT scope tun` (full system TUN; recommended if isolated mode shows no adapter)
  * **Scope (Linux / VPS):** `VoidPT scope isolated` (WARP isolated SOCKS listener on `127.0.0.1:40000`, leaves SSH/normal routing intact)
  * **Protocol:** WireGuard (MASQUE uses UDP 443, which some ISPs throttle or block)
  * **Switches:** `VoidPT worker keeper on`, `VoidPT worker guard on`, `VoidPT auto-resume on`, `VoidPT auto-repair on`
  * **Strict mode:** `VoidPT strict off` for normal use; enable only if you prefer a failed request over a direct fallback.

### Method 2: Clean WireGuard Endpoints (Best for ISP Throttling / Restricted Countries)
* **Best for:** Networks where Cloudflare's default Anycast IPs are throttled or blocked (`CF_HAPPY_EYEBALLS_MITM_FAILURE`).
* **Recommended settings:**
  1. `VoidPT mode clean`
  2. `VoidPT endpoint test` — benchmark the built-in Anycast endpoint list.
  3. `VoidPT endpoint apply 162.159.192.1:2408` (or another responsive endpoint/port).
  4. Or run `VoidPT endpoint heal` to benchmark and apply the fastest responsive endpoint automatically.

### Method 3: Tor Network (Best for Strict Censorship & Maximum Privacy)
* **Best for:** Networks that block UDP/WireGuard or require decentralized exit nodes.
* **Recommended settings:**
  1. `VoidPT tor on` — starts an isolated portable Tor daemon on `127.0.0.1:9050` with control port `9051`.
  2. If you already run Tor Browser, VoidPT automatically hooks into port `9150`.
  3. `VoidPT mode tor`
  4. On rate limits, `VoidPT hop` requests a new circuit (`SIGNAL NEWNYM`) and waits for a different IPv4 exit address.

### Method 4: Custom Proxy Pool (Clash / V2Ray / Xray / sing-box / Residential)
* **Best for:** Existing proxy subscriptions or local proxy clients.
* **Recommended settings:**
  1. `VoidPT proxy set 127.0.0.1:7890 --type http` (or `--type socks5`).
  2. For a pool, pass a comma/semicolon-separated list: `VoidPT proxy set "127.0.0.1:7890,127.0.0.1:10808" --type socks5`.
  3. `VoidPT mode custom`
  4. `VoidPT proxy rotate` switches to the next working node and verifies its exit IP.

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

1. **Server-Side Quota (IP-Based):** OpenCode's backend applies free-tier limits to the incoming public IP address, and the allowance is shared across the free models. Rotating the IPv6 `/64` presents a different address, which is the behavior the rotator relies on. The check uses the address seen from outside, not the local WARP adapter. If WARP cannot carry IPv6, requests leave over IPv4 or a direct route and no amount of `/64` rotation changes the server-side bucket. `VoidPT status` reports that case instead of claiming success.
2. **Client-Side Lockout Removal:** When OpenCode hits a rate limit, the local Electron app writes a lockout timestamp into `%APPDATA%\ai.opencode.desktop\drafts.sqlite` (`state` table). Zen Guard deletes this key (`DELETE FROM state WHERE key IN ('free-limit', 'go-upsell')`).
3. **History Preservation:** The reset only touches those lockout keys. Chat history, system prompts, code blocks, and context in the `document` and `session_v2` tables are left unchanged.
4. **Resume:** VoidPT reloads the active OpenCode session and sends `continue{ENTER}` when it can be focused safely; otherwise it falls back to a CLI resume (`opencode run --continue "continue"`).

---

## Troubleshooting Playbook

### 1. What to do when you hit a rate limit wall
* **Automatic behavior:** With Zen Guard and Auto-Resume on, the guard rotates the egress address, clears the client lockout, and attempts to resume the session. A rotation usually completes within a minute.
* **If the limit comes back on a confirmed new address:** the free allowance is not following your IP. After two confirmed new IPv6 addresses, auto-fix keeps rotating on the normal cooldown and automatically sends `continue` to the chat after each fresh address instead of pausing until 00:00 UTC. You can still use another provider (`/connect`), subscribe to OpenCode Go, or run `VoidPT hop` to force another address immediately.
* **Manual override:** `VoidPT hop` rotates now. In the TUI, press `h`.

### 2. What to do if OpenCode shows "You've reached your free usage limit" in an existing chat
* **Cause:** The client app is still holding the lockout timestamp in `drafts.sqlite`.
* **Fix:** Run `VoidPT deep-reset` (or `VoidPT deep-reset -y` in scripts), or press `Ctrl+R` in OpenCode. This clears the banner and unlocks the input bar.

### 3. What to do if you get `Connection lost while reading the response: ECONNRESET`
* **What it means:** OpenCode had already received part of a response when the TCP stream ended abruptly. Common causes are a Cloudflare edge recycling a long-lived connection, an ISP or WARP path reset, or the provider closing an idle stream. It is not automatically a quota error, and it does not prove that WARP is down.
* **Mitigations built in:**
  1. The proxy does not buffer bytes past `CONNECT`, and uses TCP keepalive + `TCP_NODELAY`.
  2. Mid-stream resets are logged as `stream_reset` and counted separately from connection failures.
  3. A pinned Cloudflare edge that cuts two live streams within five minutes is retired for new connections.
  4. WARP tunnel repair is deferred while another proxy tunnel is active, so a repair cannot kill a response that is still generating.
* **If it keeps happening:**
  1. Run `VoidPT logs proxy -f` and inspect recent events.
  2. Run `VoidPT edge reroll` or `VoidPT hop` to move to a fresh exit.
  3. Keep Auto-Repair on: `VoidPT auto-repair on`.
  4. Do not delete the WARP registration. If WARP itself is disconnected, run `VoidPT warp repair`.
  5. If you use Full TUN, make sure no third-party VPN is bound to the same Wintun adapter. If you use isolated mode, confirm `127.0.0.1:40000` is listening.

### 3.1 What to do if OpenCode returns `503 Service Unavailable`
* **Cause:** The selected Cloudflare edge or WARP tunnel stopped answering. A stale edge, ISP UDP drop, or a proxy that is not running can all produce a 503.
* **Fix:**
  1. Run `VoidPT logs proxy -n 40` and check the last events.
  2. Run `VoidPT warp repair` if the tunnel is down, or `VoidPT edge reroll` if only the edge is failing.
  3. Leave Auto-Repair on. It retries safe fixes with cooldowns instead of looping.
  4. Run `VoidPT fix` to apply every recommended fix for the current state.

### 4. What to do if WARP keeps reconnecting or looping (`Connecting...`)
* **Cause:** ISP UDP packet drops or corrupt local WireGuard keys.
* **Fix:**
  1. Run `VoidPT warp repair`. This rotates cryptographic keys without deleting your device identity.
  2. Run `VoidPT endpoint test`, then `VoidPT endpoint heal` (or `VoidPT endpoint apply <ip:port>`) to bind to a reliable IP/port such as `162.159.192.1:2408` or port `500`.

### 5. What to do if WARP shows "Network: unstable"
* **Notice:** Cloudflare WARP can report `Network: unstable` when latency is high or during initial packet bursts. It does not necessarily mean your internet is down. VoidPT treats "unstable" as healthy traffic. Do not disconnect or delete your registration.

### 6. What to do if you get `CF_HAPPY_EYEBALLS_MITM_FAILURE`
* **Cause:** MASQUE protocol (UDP 443) blocked by ISP or stale Anycast routing.
* **Fix:** Run `VoidPT warp repair` (or `VoidPT mode warp` / reinstall with `VoidPT install`) to lock the tunnel into WireGuard mode, which bypasses MASQUE MITM checks.

### 7. What to do if port 42914 or 41987 is already in use
* **Cause:** OpenCode's managed service (42914) or this proxy (41987) did not release its socket, usually after a forced shutdown.
* **Fix:** Run `VoidPT fix fix_port` (or `VoidPT fix`). The app stops and restarts the OpenCode service through its own CLI, then re-wires and verifies the local proxy.

### 8. Windows SmartScreen or antivirus warning
* **Cause:** PyInstaller one-file executables are occasionally flagged by heuristics or reputation checks. This is more common for unsigned binaries.
* **What the build does:** The build uses `--noupx` and embeds a version resource to reduce avoidable heuristic triggers.
* **Options:** Build from source, verify the downloaded file's SHA-256 hash, or sign the executable with your own code-signing certificate (`OUC_SIGN_PFX` + `OUC_SIGN_PASSWORD`, or `OUC_SIGN_THUMBPRINT`). A trusted signature is the reliable way to clear SmartScreen reputation warnings.

---

## Routing Architecture

```
[ OpenCode CLI / TUI ]
            |
            v  HTTP / HTTPS via service.json or lane env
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
* **Systemd daemons:** installs `VoidPT-keeper.service` (root) and `VoidPT-guard.service` (user). The installer enables lingering where possible so the user guard survives logout on a headless VPS.
* **Cloud VPS safe:** adds firewall rules that allow SSH (port 22 and custom ports) and keeps WARP in isolated proxy mode so the system's normal routing stays in place.
* **Sudoers:** only the exact commands used by the workers are passwordless: `warp-cli`, `systemctl stop/start VoidPT-keeper`, and the resolved `iptables` / `ip6tables` list checks. The guard never falls back to interactive `sudo`, which would hang without a TTY.
* **Rotation:** the guard writes `$DEST/keeper.pause`, stops the keeper, rotates, then removes the pause file and starts the keeper. A keeper tick cannot reconnect WARP in the middle of a rotation.
* **Existing chat unlock:** clears the lockout keys from `~/.config/ai.opencode.desktop/drafts.sqlite` and runs `nohup opencode run --continue "continue" &` after a successful rotation.

### If something fails on Linux
* Run `VoidPT-doctor`. It checks the lane proxy import from `$DEST/python`, WARP port `40000`, the kill-switch (TUN only), both services, the shim, and stale pause files.
* `WARP proxy port 40000 is not listening` → restart the keeper: `sudo systemctl restart VoidPT-keeper`.
* `Linux lane proxy missing` → rerun `bash install.sh`; the Python modules were not deployed.
* A stuck `$DEST/keeper.pause` after a killed rotation → remove it, then restart the keeper. The doctor warns about this file.
* Do not point OpenCode directly at `socks5://127.0.0.1:40000`. Use the `opencode` shim; it starts the HTTP CONNECT proxy that Bun actually honors.

---

## Building from Source

Requirements: Python 3.10+ and the packages in `requirements.txt`. No Node.js or GUI packages are required.

```powershell
python -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\build_cli.ps1
```

`build_cli.ps1` packages `src/ouc_cli.py`, the backend and worker scripts into the console executable **`VoidPT.exe`** with the branded `voidpt.ico` icon and 4.0.0 version metadata (use `-SkipPublish` to keep it in the staging folder only). It publishes to the project root and refreshes the installed copy when `%LOCALAPPDATA%\VoidPT` exists.

The build disables UPX and uses a retrying file swap so an open executable produces a clear error instead of a Windows `WinError 5`. To sign the result, set `OUC_SIGN_PFX` and `OUC_SIGN_PASSWORD` (or `OUC_SIGN_THUMBPRINT`) before building; `signtool.exe` must be on `PATH`.

---

## Author & Credits

- **VoidPT terminal interface, packaging and branding:** [limoonsdev](https://github.com/limoonsdev).
- **Original project, engine and architecture:** **[Avatar (ShadowySphinX)](https://github.com/ShadowySphinX)** — [Opencode-Unlimited-Limit-Bypass](https://github.com/ShadowySphinX/Opencode-Unlimited-Limit-Bypass-).
- This build preserves the original author's MIT copyright notice and credits them in the app's **About** screen. The original project asks users not to rebrand and launch it as their own; this interface is an explicit, credited derivative.

---

## License

MIT License. Copyright (c) 2026 Avatar (ShadowySphinX). VoidPT interface additions copyright (c) 2026 limoonsdev.
