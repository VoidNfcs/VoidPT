"use client";

import * as React from "react";
import {
  ArrowUpRight,
  Check,
  CircleSlash2,
  Clock3,
  Copy,
  Globe2,
  History,
  Layers,
  MonitorPlay,
  RefreshCw,
  RotateCw,
  ShieldCheck,
  Sparkles,
  Terminal,
  X,
  Zap,
} from "lucide-react";
import { toast } from "sonner";

import { HealthPanel } from "@/components/health-panel";
import { ModeQuickSwitch } from "@/components/mode-selector";
import { LogViewer } from "@/components/log-viewer";
import { PageHeader, SectionLabel } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { StatusDot, StatusPill } from "@/components/status";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn, formatRelative, plural, shortAddress } from "@/lib/utils";

function QuickAction({
  icon: Icon,
  title,
  subtitle,
  onClick,
  primary,
  loading,
  disabled,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  subtitle: string;
  onClick: () => void;
  primary?: boolean;
  loading?: boolean;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "group relative flex items-center gap-3 overflow-hidden rounded-xl border p-3 text-left transition-all duration-300 disabled:opacity-50",
        primary
          ? "border-white/90 bg-zinc-50 text-zinc-950 shadow-[0_16px_50px_-24px_rgba(255,255,255,0.5)] hover:bg-white"
          : "border-white/[0.06] bg-white/[0.025] text-zinc-200 hover:border-white/[0.12] hover:bg-white/[0.045]",
      )}
    >
      <span
        className={cn(
          "flex size-9 shrink-0 items-center justify-center rounded-lg border transition-transform duration-300 group-hover:scale-105",
          primary
            ? "border-black/10 bg-black text-white"
            : "border-white/[0.07] bg-white/[0.04] text-zinc-400",
        )}
      >
        {loading ? <RefreshCw className="size-4 animate-spin" /> : <Icon className="size-4" />}
      </span>
      <span className="min-w-0 flex-1">
        <span className={cn("block truncate text-[12px] font-medium", primary && "text-zinc-950")}>
          {title}
        </span>
        <span
          className={cn(
            "mt-0.5 block truncate text-[10px]",
            primary ? "text-zinc-600" : "text-zinc-600",
          )}
        >
          {subtitle}
        </span>
      </span>
      <ArrowUpRight
        className={cn(
          "size-3.5 shrink-0 transition-all duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5",
          primary ? "text-zinc-500" : "text-zinc-700 group-hover:text-zinc-400",
        )}
      />
    </button>
  );
}

function RouteFact({ label, value, mono = true }: { label: string; value: React.ReactNode; mono?: boolean }) {
  return (
    <div className="min-w-0 rounded-lg border border-white/[0.05] bg-white/[0.02] px-2.5 py-2">
      <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">{label}</div>
      <div className={cn("mt-1 truncate text-[11px] text-zinc-300", mono && "font-mono")}>{value}</div>
    </div>
  );
}

function ActivityRow({
  ok,
  title,
  detail,
  time,
  last,
}: {
  ok: boolean;
  title: string;
  detail: string;
  time: string;
  last?: boolean;
}) {
  return (
    <div className="relative flex gap-3 pb-3.5 last:pb-0">
      {!last ? (
        <span className="absolute left-[9px] top-5 h-[calc(100%-12px)] w-px bg-white/[0.06]" />
      ) : null}
      <span
        className={cn(
          "relative z-10 mt-0.5 flex size-[19px] shrink-0 items-center justify-center rounded-full border",
          ok
            ? "border-emerald-400/25 bg-emerald-400/[0.09] text-emerald-300"
            : "border-red-400/25 bg-red-400/[0.09] text-red-300",
        )}
      >
        {ok ? <Check className="size-2.5" strokeWidth={3} /> : <X className="size-2.5" strokeWidth={3} />}
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-2">
          <span className="truncate text-[11px] font-medium text-zinc-300">{title}</span>
          <span className="shrink-0 text-[9.5px] text-zinc-700">{time}</span>
        </div>
        <p className="mt-0.5 line-clamp-2 text-[10px] leading-relaxed text-zinc-600">{detail}</p>
      </div>
    </div>
  );
}

const ACTION_LABELS: Record<string, string> = {
  hop: "Rotated to a fresh identity",
  start_keeper: "Started the background proxy",
  restart_keeper: "Restarted the background proxy",
  connect_warp: "Reconnected WARP",
  repair_warp: "Rebuilt the WARP tunnel",
};

function syncLabel(lastUpdated: number | null | undefined, now: number): string {
  if (!lastUpdated) return "—";
  const seconds = Math.max(0, Math.round((now - lastUpdated) / 1000));
  return seconds < 5 ? "just now" : formatRelative(Math.floor(lastUpdated / 1000));
}

export function OverviewPage() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.pending);
  const refreshing = useAppStore((s) => s.refreshing);
  const refresh = useAppStore((s) => s.refresh);
  const setPage = useAppStore((s) => s.setPage);
  const lastUpdated = useAppStore((s) => s.lastUpdated);

  const [now, setNow] = React.useState(() => Date.now());
  React.useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const warp = state?.warp;
  const services = state?.services;
  const egress = state?.egress;
  const stats = state?.stats;
  const mode = egress?.mode ?? "warp";
  const connected = Boolean(warp?.connected);
  const isCustom = mode === "custom";
  const isTor = mode === "tor";

  const egressLabel = isCustom
    ? egress?.custom_current_node || "Custom proxy pool"
    : isTor
      ? egress?.tor_target || "Tor circuit"
      : warp?.egress_prefix || warp?.adapter_v6 || "No identity yet";

  const adapterLabel = isCustom
    ? egress?.custom_current_node || "—"
    : isTor
      ? egress?.tor_target || "—"
      : warp?.adapter_v6 || "—";

  const lastUpdatedLabel = syncLabel(lastUpdated, now);

  const copyValue = async (value?: string) => {
    if (!value) return;
    const result = await callApi<{ ok: boolean; message: string }>("copy_text", value);
    if (result?.ok) toast.success("Copied to clipboard.");
  };

  const toggleLabel = connected ? "Disconnect WARP" : "Connect WARP";

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Control center"
        title="Overview"
        description="Your OpenCode lane at a glance — live identity, tunnel health and one-click controls."
        actions={
          <>
            <Badge variant="outline" className="h-8 gap-1.5 px-2.5 font-normal">
              <Clock3 className="size-3 text-zinc-600" />
              synced {lastUpdatedLabel}
            </Badge>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void refresh(true, false)}
              loading={refreshing}
            >
              <RefreshCw />
              Refresh
            </Button>
          </>
        }
      />

      <HealthPanel />

      <div className="mt-3 grid gap-2 md:grid-cols-2 xl:grid-cols-4">
        <QuickAction
          icon={MonitorPlay}
          title="Launch OpenCode"
          subtitle="Desktop app through the protected lane"
          primary
          loading={pending.launchDesktop}
          onClick={() =>
            void run("launchDesktop", () => callApi("launch_desktop"), {
              loading: "Launching OpenCode Desktop…",
            })
          }
        />
        <QuickAction
          icon={Terminal}
          title="Open CLI session"
          subtitle="Zen Lane terminal with IPv6 egress"
          loading={pending.launchCli}
          onClick={() =>
            void run("launchCli", () => callApi("launch_cli"), {
              loading: "Opening CLI terminal…",
            })
          }
        />
        <QuickAction
          icon={RotateCw}
          title="Rotate identity"
          subtitle={`${stats?.hops ?? 0} rotation${(stats?.hops ?? 0) === 1 ? "" : "s"} this install`}
          loading={pending.hop}
          onClick={() =>
            void run("hop", () => callApi("hop_now"), {
              loading: "Rotating egress identity…",
            })
          }
        />
        <QuickAction
          icon={connected ? CircleSlash2 : Zap}
          title={toggleLabel}
          subtitle={connected ? "Return to direct egress" : "Restore the Cloudflare tunnel"}
          loading={pending.warpToggle}
          onClick={() =>
            void run(
              "warpToggle",
              () => callApi(connected ? "warp_disconnect" : "warp_connect"),
              { loading: connected ? "Disconnecting WARP…" : "Connecting WARP…" },
            )
          }
        />
      </div>

      <SectionLabel className="mt-6" aside={<span className="text-[10px] text-zinc-700">live telemetry</span>}>
        Connection
      </SectionLabel>
      <div className="grid gap-2.5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          icon={Globe2}
          label={isCustom ? "Proxy egress" : isTor ? "Tor exit" : "Public /64"}
          value={shortAddress(egressLabel, 24)}
          hint={
            isCustom || isTor
              ? "Click to copy the active node"
              : warp?.egress_ip || "Waiting for a public identity"
          }
          badge={
            <Badge variant={connected ? "success" : "warning"} dot>
              {isCustom ? "Custom" : isTor ? "Tor" : warp?.is_cf ? "Cloudflare" : "WARP"}
            </Badge>
          }
          onClick={() => void copyValue(warp?.egress_ip || egressLabel)}
        />
        <StatCard
          icon={Layers}
          label="Tunnel interface"
          value={shortAddress(adapterLabel, 22)}
          hint={isCustom ? "Pool node in rotation" : isTor ? "SOCKS listener" : "WireGuard adapter address"}
          badge={
            <Badge variant="secondary" className="uppercase">
              {mode}
            </Badge>
          }
          onClick={() => void copyValue(adapterLabel)}
        />
        <StatCard
          icon={Sparkles}
          label="Pinned edge"
          value={state?.lane.edge_override === "auto" ? "Auto-random" : shortAddress(state?.lane.pinned_edge, 24)}
          hint={`${plural(state?.lane.edge_pool.length ?? 0, "live AAAA edge")} in pool`}
          badge={
            <Button
              size="xs"
              variant="ghost"
              className="h-5 px-1.5 text-[9px]"
              loading={pending.rerollEdge}
              onClick={(event) => {
                event.stopPropagation();
                void run("rerollEdge", () => callApi("reroll_edge"), {
                  loading: "Re-rolling edge…",
                });
              }}
            >
              Re-roll
            </Button>
          }
        />
        <StatCard
          icon={History}
          label="Rotation history"
          value={stats?.hops ?? 0}
          mono={false}
          hint={`${plural(stats?.blacklist_count ?? 0, "burned prefix")} · last ${formatRelative(stats?.last_hop)}`}
          badge={<Badge variant="brand">{plural(stats?.db.sessions ?? 0, "session")} safe</Badge>}
          onClick={() => setPage("logs")}
        />
      </div>

      <div className="mt-6 grid gap-3 xl:grid-cols-[1.15fr_0.85fr]">
        <Card className="overflow-hidden">
          <div className="flex items-start justify-between gap-3 border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="text-[12px] font-semibold text-zinc-200">Active route</div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Switch how OpenCode leaves your machine.
              </p>
            </div>
            <Button
              size="xs"
              variant="ghost"
              className="text-zinc-500"
              onClick={() => setPage("routing")}
            >
              Configure
              <ArrowUpRight className="size-3" />
            </Button>
          </div>
          <div className="space-y-3 p-4">
            <ModeQuickSwitch />
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              <RouteFact
                label="Scope"
                value={
                  mode === "warp" || mode === "clean"
                    ? egress?.warp_scope === "tun"
                      ? "Full TUN"
                      : "App-only"
                    : mode === "tor"
                      ? "Tor circuit"
                      : egress?.custom_type?.toUpperCase() || "Proxy"
                }
                mono={false}
              />
              <RouteFact label="Local proxy" value={`127.0.0.1:${services?.proxy_port ?? 41987}`} />
              <RouteFact
                label="Strict mode"
                value={
                  <span className={state?.lane.strict_mode ? "text-amber-300" : "text-zinc-400"}>
                    {state?.lane.strict_mode ? "Fail closed" : "Direct fallback"}
                  </span>
                }
                mono={false}
              />
              <RouteFact
                label="Saved work"
                value={`${plural(stats?.db.projects ?? 0, "project")} · ${plural(stats?.db.sessions ?? 0, "chat")}`}
                mono={false}
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/[0.05] bg-white/[0.015] px-3 py-2">
              <div className="flex items-center gap-2 text-[10px] text-zinc-600">
                <StatusDot tone={connected || isCustom || (isTor && egress?.tor_active) ? "ok" : "bad"} pulse={connected} />
                <span>
                  {isCustom
                    ? "Traffic leaves through your custom proxy pool"
                    : isTor
                      ? "Traffic leaves through a three-hop Tor circuit"
                      : connected
                        ? "Traffic leaves through Cloudflare WARP"
                        : "Traffic is not protected right now"}
                </span>
              </div>
              <Button
                size="xs"
                variant={connected ? "ghost" : "secondary"}
                loading={pending.warpToggle}
                onClick={() =>
                  void run(
                    "warpToggle",
                    () => callApi(connected ? "warp_disconnect" : "warp_connect"),
                    { loading: connected ? "Disconnecting WARP…" : "Connecting WARP…" },
                  )
                }
              >
                {toggleLabel}
              </Button>
            </div>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="flex items-start justify-between gap-3 border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="text-[12px] font-semibold text-zinc-200">Protection</div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Background services guarding the lane.
              </p>
            </div>
            <Button size="xs" variant="ghost" className="text-zinc-500" onClick={() => setPage("protection")}>
              Manage
              <ArrowUpRight className="size-3" />
            </Button>
          </div>
          <div className="divide-y divide-white/[0.045]">
            {[
              {
                label: "WARP Keeper",
                desc: "Keeps the tunnel alive and hosts the proxy",
                on: services?.keeper_running,
                state: services?.keeper_running ? "running" : "stopped",
              },
              {
                label: "Zen Guard",
                desc: "Detects quota walls and rotates automatically",
                on: services?.guard_running,
                state: services?.guard_running ? "watching" : "off",
              },
              {
                label: "Desktop app proxy",
                desc: "Routes OpenCode Desktop through the local lane",
                on: state?.lane.desktop_service_wired,
                state: state?.lane.desktop_service_wired ? "wired" : "direct",
              },
              {
                label: "Auto-repair",
                desc: "Recovers dropped routes without changing your mode",
                on: state?.auto_repair.enabled,
                state: state?.auto_repair.enabled ? "watching" : "off",
              },
              {
                label: "Auto-resume",
                desc: "Sends “continue” after a successful rotation",
                on: services?.auto_resume,
                state: services?.auto_resume ? "active" : "off",
              },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-3 px-4 py-2.5">
                <StatusDot tone={item.on ? "ok" : "idle"} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[11.5px] font-medium text-zinc-300">{item.label}</div>
                  <div className="truncate text-[10px] text-zinc-600">{item.desc}</div>
                </div>
                <span className="shrink-0 font-mono text-[9px] uppercase tracking-wider text-zinc-600">
                  {item.state}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="mt-3 grid gap-3 xl:grid-cols-[0.82fr_1.18fr]">
        <Card className="overflow-hidden">
          <div className="flex items-start justify-between gap-3 border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="text-[12px] font-semibold text-zinc-200">Recovery activity</div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                {state?.auto_repair.status || "Watching for connection problems"}
              </p>
            </div>
            <StatusPill tone={state?.auto_repair.enabled ? "ok" : "idle"} pulse={state?.auto_repair.enabled}>
              {state?.auto_repair.enabled ? "Auto" : "Off"}
            </StatusPill>
          </div>
          <div className="p-4">
            {state?.auto_repair.actions.length ? (
              state.auto_repair.actions.slice(0, 4).map((action, index, list) => (
                <ActivityRow
                  key={`${action.ts}-${action.action}`}
                  ok={action.ok}
                  title={ACTION_LABELS[action.action] || action.action}
                  detail={`${action.reason}${action.message ? ` — ${action.message}` : ""}`}
                  time={formatRelative(action.ts)}
                  last={index === Math.min(3, list.length - 1)}
                />
              ))
            ) : (
              <div className="flex flex-col items-center justify-center py-8 text-center">
                <ShieldCheck className="size-6 text-zinc-700" />
                <div className="mt-2 text-[11px] text-zinc-500">No repairs needed</div>
                <div className="mt-0.5 text-[10px] text-zinc-700">
                  Auto-repair is standing by for dropped routes.
                </div>
              </div>
            )}
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="flex items-start justify-between gap-3 border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="text-[12px] font-semibold text-zinc-200">Live activity</div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Direct tail of the worker and proxy logs.
              </p>
            </div>
            <Button size="xs" variant="ghost" className="text-zinc-500" onClick={() => setPage("logs")}>
              Open logs
              <ArrowUpRight className="size-3" />
            </Button>
          </div>
          <div className="p-3">
            <LogViewer compact />
          </div>
        </Card>
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-white/[0.05] pt-3 text-[9.5px] text-zinc-700">
        <span className="inline-flex items-center gap-1.5">
          <StatusDot tone={state?.health.status === "ok" ? "ok" : "warn"} />
          {state?.health.title ?? "Loading telemetry"}
        </span>
        <span className="font-mono">VoidPT · limoonsdev</span>
      </div>
    </div>
  );
}
