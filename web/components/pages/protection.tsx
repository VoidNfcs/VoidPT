"use client";

import * as React from "react";
import {
  Activity,
  Flame,
  HeartPulse,
  Lock,
  MonitorSmartphone,
  Play,
  Power,
  Rocket,
  Shield,
  ShieldCheck,
  ShieldQuestion,
  Skull,
  Sparkles,
  Timer,
  Zap,
} from "lucide-react";

import { ControlRow, SettingRow, MicroBadge } from "@/components/control-row";
import { PageHeader, SectionLabel } from "@/components/page-header";
import { StatusDot, StatusPill } from "@/components/status";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { formatRelative, heartbeatLabel } from "@/lib/utils";

export function ProtectionPage() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.pending);
  const [confirmReset, setConfirmReset] = React.useState(false);
  const [confirmUninstall, setConfirmUninstall] = React.useState(false);

  const services = state?.services;
  const lane = state?.lane;
  const repair = state?.auto_repair;

  const keeperBeat = heartbeatLabel(services?.keeper_heartbeat);
  const guardBeat = heartbeatLabel(services?.guard_heartbeat);

  const toggle = (key: string, method: string, label: string) => async (value: boolean) => {
    await run(key, () => callApi(method, value), {
      loading: `${value ? "Enabling" : "Disabling"} ${label}…`,
    });
  };

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Defense"
        title="Protection"
        description="Background workers keep the lane alive, watch for quota walls and repair dropped routes automatically."
        actions={
          <>
            <StatusPill tone={services?.is_admin ? "ok" : "warn"}>
              {services?.is_admin ? "Administrator" : "Standard user"}
            </StatusPill>
            <Button
              size="sm"
              variant="secondary"
              loading={pending["fix-all"]}
              onClick={() =>
                void run("fix-all", () => callApi("fix_everything"), {
                  loading: "Running full repair…",
                })
              }
            >
              <Sparkles />
              Fix everything
            </Button>
          </>
        }
      />

      <div className="grid gap-3 xl:grid-cols-[1.05fr_0.95fr]">
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <ShieldCheck className="size-3.5 text-emerald-400/80" />
                Always-on services
              </div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                These keep OpenCode connected and unlimited while you work.
              </p>
            </div>
            <StatusPill tone={services?.keeper_running && services?.guard_running ? "ok" : "warn"}>
              {services?.keeper_running && services?.guard_running ? "Armed" : "Partial"}
            </StatusPill>
          </div>
          <ControlRow
            icon={HeartPulse}
            title="WARP Keeper"
            description={`Tunnel + local proxy · heartbeat ${keeperBeat.label}`}
            tooltip="The keeper holds the WireGuard tunnel open and hosts the loopback proxy on 127.0.0.1 that OpenCode uses. It restarts itself if it dies."
            checked={Boolean(services?.keeper_running)}
            loading={pending["keeper"]}
            onCheckedChange={async (value) => {
              await run("keeper", () => callApi("toggle_worker", "keeper", value), {
                loading: `${value ? "Starting" : "Stopping"} WARP Keeper…`,
              });
            }}
            badge={
              <MicroBadge tone={services?.keeper_running ? "ok" : "neutral"}>
                {services?.keeper_running ? "running" : "stopped"}
              </MicroBadge>
            }
          />
          <ControlRow
            icon={Shield}
            title="Zen Guard"
            description={`Quota watchdog + auto-rotation · heartbeat ${guardBeat.label}`}
            tooltip="Zen Guard tails the OpenCode log. When it sees a fresh free-limit error it triggers a rotation and (optionally) resumes your chat."
            checked={Boolean(services?.guard_running)}
            loading={pending["guard"]}
            onCheckedChange={async (value) => {
              await run("guard", () => callApi("toggle_worker", "guard", value), {
                loading: `${value ? "Starting" : "Stopping"} Zen Guard…`,
              });
            }}
            badge={
              <MicroBadge tone={services?.guard_running ? "ok" : "neutral"}>
                {services?.guard_running ? "watching" : "off"}
              </MicroBadge>
            }
          />
          <ControlRow
            icon={Sparkles}
            title="Auto-repair"
            description={repair?.status || "Fixes dropped routes and stale tunnels automatically"}
            tooltip="Watches for proxy errors, stream resets and unreachable upstreams. Repairs the smallest thing that works, up to a rate limit per hour."
            checked={Boolean(repair?.enabled)}
            loading={pending["repair"]}
            onCheckedChange={toggle("repair", "toggle_auto_repair", "auto-repair")}
            badge={
              <MicroBadge tone={repair?.enabled ? "ok" : "neutral"}>
                {repair?.enabled ? `${repair.max_per_hour}/hr cap` : "manual"}
              </MicroBadge>
            }
          />
          <ControlRow
            icon={Timer}
            title="Auto-resume"
            description="Sends “continue” to OpenCode after a successful rotation"
            tooltip="After a new identity is confirmed, the app sends a continuation prompt so your chat picks up exactly where it stopped."
            checked={Boolean(services?.auto_resume)}
            loading={pending["resume"]}
            onCheckedChange={toggle("resume", "toggle_auto_resume", "auto-resume")}
          />
          <ControlRow
            icon={MonitorSmartphone}
            title="OpenCode Desktop proxy"
            description="Wires the desktop app through the local protected lane"
            tooltip="Points OpenCode Desktop at the loopback lane so all of its traffic is routed through WARP, Tor or your custom proxy."
            checked={Boolean(lane?.desktop_service_wired)}
            loading={pending["desktopproxy"]}
            onCheckedChange={toggle("desktopproxy", "toggle_desktop_service_proxy", "desktop proxy")}
            badge={
              <MicroBadge tone={lane?.desktop_service_wired ? "ok" : "neutral"}>
                {lane?.desktop_service_wired ? "wired" : "direct"}
              </MicroBadge>
            }
          />
        </Card>

        <div className="space-y-3">
          <Card className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-white/[0.05] px-4 py-3.5">
              <div>
                <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                  <Lock className="size-3.5 text-sky-400/80" />
                  Network hardening
                </div>
                <p className="mt-0.5 text-[10.5px] text-zinc-600">
                  Tune how strict the lane is when the network misbehaves.
                </p>
              </div>
            </div>
            <ControlRow
              icon={ShieldQuestion}
              title="Strict mode"
              description="Fail closed — never fall back to your real IP"
              tooltip="When on, requests fail rather than leaking around the tunnel. Leave off if you prefer OpenCode to keep working when the route drops."
              checked={Boolean(lane?.strict_mode)}
              loading={pending["strict"]}
              onCheckedChange={toggle("strict", "toggle_strict_mode", "strict mode")}
              danger
            />
            <ControlRow
              icon={Flame}
              title="Firewall kill-switch"
              description="Block OpenCode from bypassing the lane"
              tooltip="Installs a Windows Firewall rule that prevents OpenCode from reaching the internet directly if the proxy dies. Requires administrator."
              checked={Boolean(services?.firewall_installed)}
              loading={pending["firewall"]}
              onCheckedChange={toggle("firewall", "toggle_firewall", "firewall")}
              danger={!services?.firewall_installed}
              disabled={!services?.is_admin && !services?.firewall_installed}
            />
            <ControlRow
              icon={Rocket}
              title="Start with Windows"
              description="Launch the keeper and guard at logon"
              tooltip="Registers scheduled tasks so protection starts silently when you sign in."
              checked={Boolean(services?.keeper_task && services?.guard_task)}
              loading={pending["autostart"]}
              onCheckedChange={async (value) => {
                await toggle("autostart", "toggle_autostart", "auto-start")(value);
              }}
            />
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-white/[0.05] px-4 py-3.5">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <Activity className="size-3.5 text-indigo-400/80" />
                Recovery cap
              </div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Auto-repair will never do more than {repair?.max_per_hour ?? 6} actions per hour.
              </p>
            </div>
            <div className="space-y-2 p-4">
              {repair?.actions?.length ? (
                repair.actions.slice(0, 4).map((item) => (
                  <div
                    key={`${item.ts}-${item.action}`}
                    className="flex items-center gap-2.5 rounded-lg border border-white/[0.05] bg-white/[0.018] px-3 py-2"
                  >
                    <StatusDot tone={item.ok ? "ok" : "bad"} />
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-[10.5px] text-zinc-300">
                        {item.action} · {item.reason}
                      </div>
                      <div className="truncate text-[9.5px] text-zinc-700">{item.message}</div>
                    </div>
                    <span className="shrink-0 text-[9px] text-zinc-700">{formatRelative(item.ts)}</span>
                  </div>
                ))
              ) : (
                <div className="rounded-lg border border-dashed border-white/[0.07] px-3 py-6 text-center">
                  <ShieldCheck className="mx-auto size-5 text-zinc-700" />
                  <p className="mt-1.5 text-[10.5px] text-zinc-600">No repairs have been needed.</p>
                </div>
              )}
            </div>
          </Card>
        </div>
      </div>

      <SectionLabel className="mt-6">Rotation & identity</SectionLabel>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="text-[12px] font-semibold text-zinc-200">Identity tools</div>
            <p className="mt-0.5 text-[10px] text-zinc-600">Force a new public footprint now.</p>
          </div>
          <div className="space-y-2 p-4">
            <Button
              className="w-full justify-start"
              variant="secondary"
              loading={pending["hop"]}
              onClick={() =>
                void run("hop", () => callApi("hop_now"), {
                  loading: "Rotating egress identity…",
                })
              }
            >
              <Zap />
              Rotate /64 now
            </Button>
            <Button
              className="w-full justify-start"
              variant="secondary"
              loading={pending["warp-repair"]}
              onClick={() =>
                void run("warp-repair", () => callApi("repair_warp_connection"), {
                  loading: "Rebuilding tunnel…",
                })
              }
            >
              <ShieldCheck />
              Rebuild WARP tunnel
            </Button>
            <Button
              className="w-full justify-start"
              variant="destructive"
              loading={pending["deepreset"]}
              onClick={() => setConfirmReset(true)}
            >
              <Skull />
              Deep reset identity
            </Button>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="text-[12px] font-semibold text-zinc-200">Background tasks</div>
            <p className="mt-0.5 text-[10px] text-zinc-600">Scheduled tasks registered in Windows.</p>
          </div>
          <div className="divide-y divide-white/[0.045]">
            <SettingRow title="Keeper task" description="Starts the proxy at logon">
              <MicroBadge tone={services?.keeper_task ? "ok" : "neutral"}>
                {services?.keeper_task ? "registered" : "missing"}
              </MicroBadge>
            </SettingRow>
            <SettingRow title="Guard task" description="Starts the quota watchdog at logon">
              <MicroBadge tone={services?.guard_task ? "ok" : "neutral"}>
                {services?.guard_task ? "registered" : "missing"}
              </MicroBadge>
            </SettingRow>
            <SettingRow title="Local proxy" description={`127.0.0.1:${services?.proxy_port ?? "—"}`}>
              <MicroBadge tone={services?.proxy_listening ? "ok" : "bad"}>
                {services?.proxy_listening ? "listening" : "offline"}
              </MicroBadge>
            </SettingRow>
            <SettingRow title="OpenCode service" description="Desktop backend endpoint">
              <Button
                size="xs"
                variant="outline"
                loading={pending["ocservice"]}
                onClick={() =>
                  void run("ocservice", () => callApi("fix_opencode_service"), {
                    loading: "Restarting OpenCode service…",
                  })
                }
              >
                <Play />
                Restart
              </Button>
            </SettingRow>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="text-[12px] font-semibold text-zinc-200">Danger zone</div>
            <p className="mt-0.5 text-[10px] text-zinc-600">Irreversible actions. Use with care.</p>
          </div>
          <div className="space-y-2 p-4">
            <Button
              className="w-full justify-start"
              variant="destructive"
              loading={pending["uninstall"]}
              onClick={() => setConfirmUninstall(true)}
            >
              <Power />
              Uninstall everything
            </Button>
            <p className="text-[9.5px] leading-relaxed text-zinc-700">
              Removes background workers, scheduled tasks, firewall rules and app data. OpenCode itself
              stays installed.
            </p>
            <div className="mt-2 flex items-center gap-2 rounded-lg border border-white/[0.05] bg-white/[0.015] px-2.5 py-2">
              <StatusDot tone={services?.is_admin ? "ok" : "warn"} />
              <span className="text-[9.5px] text-zinc-600">
                {services?.is_admin
                  ? "Running with administrator privileges"
                  : "Some actions require running as administrator"}
              </span>
            </div>
          </div>
        </Card>
      </div>

      <Dialog open={confirmReset} onOpenChange={setConfirmReset}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Deep reset identity</DialogTitle>
            <DialogDescription>
              This clears local client state, renews WireGuard keys and rotates your public IP. Your
              OpenCode projects and sessions are preserved.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setConfirmReset(false)}>
              Cancel
            </Button>
            <Button
              variant="dangerSolid"
              loading={pending["deepreset"]}
              onClick={async () => {
                await run("deepreset", () => callApi("deep_reset_identity"), {
                  loading: "Performing deep reset…",
                });
                setConfirmReset(false);
              }}
            >
              <Skull />
              Reset identity
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={confirmUninstall} onOpenChange={setConfirmUninstall}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Uninstall protection services?</DialogTitle>
            <DialogDescription>
              This removes the keeper, guard, scheduled tasks and firewall rules, then closes the app.
              You can reinstall at any time from the Setup page.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setConfirmUninstall(false)}>
              Cancel
            </Button>
            <Button
              variant="dangerSolid"
              loading={pending["uninstall"]}
              onClick={async () => {
                await run("uninstall", () => callApi("uninstall_all"), {
                  loading: "Removing services…",
                });
                setConfirmUninstall(false);
              }}
            >
              <Power />
              Uninstall
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
