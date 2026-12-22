"use client";

import * as React from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Database,
  ExternalLink,
  Globe2,
  HardDrive,
  Network,
  RefreshCw,
  ShieldCheck,
  Stethoscope,
  Terminal,
  Timer,
  Wifi,
  XCircle,
} from "lucide-react";

import { PageHeader, SectionLabel } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { StatusDot, StatusPill, toneForHealth } from "@/components/status";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn, formatBytes, formatRelative, heartbeatLabel, plural, shortAddress } from "@/lib/utils";

function CheckRow({
  ok,
  warn,
  title,
  detail,
  action,
}: {
  ok: boolean;
  warn?: boolean;
  title: string;
  detail: string;
  action?: React.ReactNode;
}) {
  const Icon = ok ? CheckCircle2 : warn ? AlertTriangle : XCircle;
  return (
    <div className="flex items-center gap-2.5 border-b border-white/[0.045] px-4 py-2.5 last:border-b-0">
      <Icon className={cn("size-3.5 shrink-0", ok ? "text-emerald-400/80" : warn ? "text-amber-400/80" : "text-red-400/80")} />
      <div className="min-w-0 flex-1">
        <div className="text-[11px] font-medium text-zinc-300">{title}</div>
        <div className="truncate text-[10px] text-zinc-600">{detail}</div>
      </div>
      {action}
    </div>
  );
}

export function DiagnosticsPage() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.pending);
  const refresh = useAppStore((s) => s.refresh);
  const refreshing = useAppStore((s) => s.refreshing);

  const warp = state?.warp;
  const services = state?.services;
  const lane = state?.lane;
  const stats = state?.stats;
  const probe = state?.probe;
  const proxy = state?.proxy;
  const health = state?.health;

  const keeperBeat = heartbeatLabel(services?.keeper_heartbeat);
  const guardBeat = heartbeatLabel(services?.guard_heartbeat);

  const checks = [
    {
      ok: Boolean(services?.proxy_listening),
      warn: false,
      title: "Local proxy listening",
      detail: services?.proxy_listening
        ? `127.0.0.1:${services.proxy_port} accepts connections`
        : `Nothing is listening on 127.0.0.1:${services?.proxy_port ?? "—"}`,
    },
    {
      ok: Boolean(warp?.connected),
      warn: Boolean(warp?.installed) && !warp?.connected,
      title: "WARP tunnel",
      detail: warp?.installed
        ? warp.connected
          ? `${warp.status_text || "connected"} · ${shortAddress(warp.adapter_v6, 28)}`
          : "Installed but disconnected"
        : "Cloudflare WARP is not installed",
    },
    {
      ok: Boolean(warp?.is_cf),
      warn: Boolean(warp?.egress_ip),
      title: "Public egress is Cloudflare",
      detail: warp?.egress_ip
        ? warp.is_cf
          ? `${warp.egress_prefix || warp.egress_ip} is in the Cloudflare range`
          : `${warp.egress_ip} is not a Cloudflare address`
        : "No public identity has been resolved yet",
    },
    {
      ok: keeperBeat.healthy && Boolean(services?.keeper_running),
      warn: Boolean(services?.keeper_running),
      title: "Keeper heartbeat",
      detail: services?.keeper_running
        ? `Last heartbeat ${keeperBeat.label}`
        : "Keeper is not running",
    },
    {
      ok: guardBeat.healthy && Boolean(services?.guard_running),
      warn: Boolean(services?.guard_running),
      title: "Guard heartbeat",
      detail: services?.guard_running
        ? `Last heartbeat ${guardBeat.label}`
        : "Zen Guard is not running",
    },
    {
      ok: Boolean(lane?.desktop_service_wired),
      warn: Boolean(lane?.desktop_path),
      title: "Desktop app wiring",
      detail: lane?.desktop_service_wired
        ? shortAddress(lane.desktop_path, 52) || "Desktop app routed through the lane"
        : "OpenCode Desktop is not pointed at the proxy",
    },
  ];

  const passCount = checks.filter((check) => check.ok).length;
  const total = checks.length;
  const score = Math.round((passCount / total) * 100);

  const proxyHealthValue = proxy?.fallback_active
    ? "Fallback active"
    : probe?.checking
      ? "Testing…"
      : probe?.code === "ok"
        ? "Reachable"
        : probe?.code || "Unknown";

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Health"
        title="Diagnostics"
        description="A live readout of every link in the chain — tunnel, proxy, workers, egress and the OpenCode service."
        actions={
          <>
            <StatusPill tone={toneForHealth(health?.status)} pulse={health?.status === "busy"}>
              {health?.status === "ok" ? `${passCount}/${total} checks pass` : health?.title ?? "Checking"}
            </StatusPill>
            <Button size="sm" variant="secondary" loading={refreshing} onClick={() => void refresh(true, false)}>
              <RefreshCw />
              Re-test
            </Button>
          </>
        }
      />

      <div className="grid gap-2.5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          icon={Activity}
          label="Live probe"
          value={probe?.checking ? "testing…" : probe?.ms ? `${probe.ms} ms` : probe?.code || "—"}
          hint={
            probe?.checking
              ? "Requesting opencode.ai through the lane"
              : probe?.ts
                ? `Last reply ${formatRelative(probe.ts)}`
                : "No probe yet"
          }
          mono={false}
          badge={
            <Badge variant={probe?.code === "ok" ? "success" : probe?.code ? "warning" : "secondary"} dot>
              {probe?.code === "ok" ? "OK" : probe?.code || "pending"}
            </Badge>
          }
        />
        <StatCard
          icon={Network}
          label="Proxy state"
          value={proxyHealthValue}
          hint={`${proxy?.active_connections ?? 0} active · ${proxy?.total_requests ?? 0} total requests`}
          mono={false}
          badge={
            <Badge variant={proxy?.fallback_active ? "warning" : "success"} dot>
              {proxy?.fallback_active ? "fallback" : "direct lane"}
            </Badge>
          }
        />
        <StatCard
          icon={Timer}
          label="5-min error budget"
          value={`${proxy?.errors_5m ?? 0}`}
          hint={`${plural(proxy?.fallbacks_5m ?? 0, "fallback")} · ${plural(proxy?.stream_resets_5m ?? 0, "reset")}`}
          mono={false}
          badge={<Badge variant={(proxy?.errors_5m ?? 0) > 0 ? "warning" : "success"}>window</Badge>}
        />
        <StatCard
          icon={HardDrive}
          label="Log footprint"
          value={formatBytes(stats?.log_size_bytes)}
          hint={`${plural(stats?.db.projects ?? 0, "project")} · ${plural(stats?.db.sessions ?? 0, "session")} · ${plural(stats?.db.messages ?? 0, "msg")}`}
          mono={false}
          badge={<Badge variant="secondary">disk</Badge>}
        />
      </div>

      <div className="mt-3 grid gap-3 xl:grid-cols-[1.1fr_0.9fr]">
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-white/[0.05] px-4 py-3.5">
            <div>
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <Stethoscope className="size-3.5 text-indigo-300/80" />
                Chain checks
              </div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Each check reflects the live state returned by the backend.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[10px] text-zinc-500">{score}%</span>
              <div className="w-20">
                <Progress value={score} className="h-1" />
              </div>
            </div>
          </div>
          {checks.map((check) => (
            <CheckRow key={check.title} {...check} />
          ))}
        </Card>

        <div className="space-y-3">
          <Card className="overflow-hidden">
            <div className="border-b border-white/[0.05] px-4 py-3">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <Globe2 className="size-3.5 text-sky-400/80" />
                Identity & route
              </div>
            </div>
            <div className="space-y-2 p-4">
              <div className="rounded-lg border border-white/[0.06] bg-black/30 px-3 py-2.5">
                <div className="text-[9px] uppercase tracking-[0.13em] text-zinc-700">Public IPv6</div>
                <div className="mt-1 break-all font-mono text-[11.5px] text-zinc-200">
                  {warp?.egress_ip || "unresolved"}
                </div>
                <div className="mt-1 flex items-center gap-1.5">
                  <StatusDot tone={warp?.is_cf ? "ok" : "warn"} />
                  <span className="text-[9.5px] text-zinc-600">
                    {warp?.egress_prefix || "no /64 prefix observed"}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Adapter</div>
                  <div className="mt-0.5 truncate font-mono text-[10px] text-zinc-400">
                    {shortAddress(warp?.adapter_v6, 18)}
                  </div>
                </div>
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Last hop</div>
                  <div className="mt-0.5 truncate font-mono text-[10px] text-zinc-400">
                    {formatRelative(stats?.last_hop)}
                  </div>
                </div>
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Failed hops</div>
                  <div className="mt-0.5 truncate font-mono text-[10px] text-zinc-400">
                    {stats?.failed_hops ?? 0}
                  </div>
                </div>
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Backoff</div>
                  <div className="mt-0.5 truncate font-mono text-[10px] text-zinc-400">
                    {stats?.backoff_until && stats.backoff_until > Date.now() / 1000
                      ? `until ${new Date(stats.backoff_until * 1000).toLocaleTimeString()}`
                      : "none"}
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-white/[0.05] px-4 py-3">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <Wifi className="size-3.5 text-emerald-400/80" />
                Tuning actions
              </div>
              <p className="mt-0.5 text-[10px] text-zinc-600">
                Targeted resets without changing your active route.
              </p>
            </div>
            <div className="grid grid-cols-2 gap-2 p-4">
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                loading={pending["clear-blacklist"]}
                onClick={() =>
                  void run("clear-blacklist", () => callApi("clear_blacklist"), {
                    loading: "Clearing blacklist…",
                  })
                }
              >
                <Database />
                Clear blacklist
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                loading={pending["refreshPool"]}
                onClick={() =>
                  void run("refreshPool", () => callApi("refresh_edge_pool"), {
                    loading: "Resolving edges…",
                  })
                }
              >
                <Cpu />
                Refresh edges
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                loading={pending["ocservice"]}
                onClick={() =>
                  void run("ocservice", () => callApi("fix_opencode_service"), {
                    loading: "Restarting service…",
                  })
                }
              >
                <Terminal />
                Restart service
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                onClick={() => void callApi("open_logs_folder").catch(() => undefined)}
              >
                <ExternalLink />
                Open data folder
              </Button>
            </div>
          </Card>
        </div>
      </div>

      <SectionLabel className="mt-6">Live health issues</SectionLabel>
      <Card className="overflow-hidden">
        {health?.issues?.length ? (
          health.issues.map((issue, index) => (
            <div
              key={`${issue.title}-${index}`}
              className="flex flex-col gap-2 border-b border-white/[0.045] px-4 py-3 last:border-b-0 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="flex items-start gap-2.5">
                <AlertTriangle
                  className={cn(
                    "mt-0.5 size-3.5 shrink-0",
                    issue.level === "bad" ? "text-red-400" : "text-amber-400",
                  )}
                />
                <div>
                  <div className="text-[11.5px] font-medium text-zinc-200">{issue.title}</div>
                  <div className="mt-0.5 text-[10.5px] text-zinc-600">{issue.detail}</div>
                </div>
              </div>
              {issue.fix ? (
                <Button
                  size="sm"
                  variant={issue.level === "bad" ? "destructive" : "secondary"}
                  loading={pending[`fix:${issue.fix}`]}
                  onClick={() =>
                    void run(`fix:${issue.fix}`, () => callApi("fix_issue", issue.fix as string), {
                      loading: "Applying fix…",
                    })
                  }
                >
                  {issue.fix_label || "Fix"}
                </Button>
              ) : null}
            </div>
          ))
        ) : (
          <div className="flex flex-col items-center justify-center px-4 py-10 text-center">
            <ShieldCheck className="size-6 text-emerald-400/70" />
            <div className="mt-2 text-[12px] font-medium text-zinc-300">All checks pass</div>
            <div className="mt-0.5 max-w-[420px] text-[10.5px] leading-relaxed text-zinc-600">
              The tunnel, local proxy, workers and OpenCode service are all healthy. Nothing to fix.
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
