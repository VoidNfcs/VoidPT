"use client";

import * as React from "react";
import {
  Copy,
  Globe2,
  Link2,
  Network,
  RadioTower,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import { PageHeader, SectionLabel } from "@/components/page-header";
import { RoutingPanel } from "@/components/mode-selector";
import { StatusPill, StatusDot } from "@/components/status";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn, shortAddress } from "@/lib/utils";

function Fact({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-3 py-2.5">
      <div className="text-[9px] font-medium uppercase tracking-[0.13em] text-zinc-700">{label}</div>
      <div className="mt-1 truncate text-[12px] text-zinc-300">{value}</div>
      {hint ? <div className="mt-0.5 truncate text-[9.5px] text-zinc-700">{hint}</div> : null}
    </div>
  );
}

export function RoutingPage() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.pending);
  const warp = state?.warp;
  const egress = state?.egress;
  const lane = state?.lane;
  const connected = Boolean(warp?.connected);
  const mode = egress?.mode ?? "warp";

  const copy = async (value?: string) => {
    if (!value) return;
    const result = await callApi<{ ok: boolean; message: string }>("copy_text", value);
    if (result?.ok) toast.success("Copied to clipboard.");
  };

  const overrideValue = lane?.edge_override || "auto";
  const pool = lane?.edge_pool ?? [];
  const overrideOptions = React.useMemo(() => {
    const values = new Set<string>(["auto", ...pool]);
    if (overrideValue !== "auto") values.add(overrideValue);
    return [...values];
  }, [pool, overrideValue]);

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Network"
        title="Routing & egress"
        description="Pick the path OpenCode uses, tune the WARP scope, and pin the Cloudflare edge that serves your requests."
        actions={
          <>
            <StatusPill
              tone={connected || mode === "custom" || (mode === "tor" && egress?.tor_active) ? "ok" : "warn"}
              pulse={warp?.rotating}
            >
              {warp?.rotating ? "Rotating" : connected ? "Route live" : "Route idle"}
            </StatusPill>
            <Button
              size="sm"
              variant="secondary"
              loading={pending.refreshPool}
              onClick={() =>
                void run("refreshPool", () => callApi("refresh_edge_pool"), {
                  loading: "Resolving opencode.ai edges…",
                })
              }
            >
              <RefreshCw />
              Resolve edges
            </Button>
          </>
        }
      />

      <div className="grid gap-3 xl:grid-cols-[1.35fr_0.65fr]">
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <div className="text-[12px] font-semibold text-zinc-200">Egress engine</div>
              <p className="mt-0.5 text-[10.5px] text-zinc-600">
                Exactly one route is active at a time. Switching is saved for future launches.
              </p>
            </div>
            <Badge variant="outline" className="uppercase">
              {mode}
            </Badge>
          </div>
          <RoutingPanel />
        </Card>

        <div className="space-y-3">
          <Card>
            <div className="flex items-center justify-between border-b border-white/[0.05] px-4 py-3">
              <div>
                <div className="text-[12px] font-semibold text-zinc-200">Identity</div>
                <p className="mt-0.5 text-[10px] text-zinc-600">What the network sees right now.</p>
              </div>
              <Button size="iconSm" variant="ghost" onClick={() => void copy(warp?.egress_ip || warp?.adapter_v6)}>
                <Copy className="size-3.5" />
              </Button>
            </div>
            <div className="space-y-2 p-4">
              <div className="rounded-lg border border-white/[0.06] bg-black/30 px-3 py-2.5">
                <div className="flex items-center gap-1.5 text-[9px] uppercase tracking-[0.13em] text-zinc-700">
                  <Globe2 className="size-3" />
                  Public egress
                </div>
                <div className="mt-1 break-all font-mono text-[11.5px] text-zinc-200">
                  {warp?.egress_ip || "checking public address…"}
                </div>
                <div className="mt-1 flex items-center gap-2">
                  <StatusDot tone={warp?.is_cf ? "ok" : "warn"} />
                  <span className="font-mono text-[9.5px] text-zinc-600">
                    {warp?.is_cf ? "Cloudflare range confirmed" : "not a Cloudflare address"}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Fact label="Adapter" value={shortAddress(warp?.adapter_v6, 17) || "—"} hint="tunnel interface" />
                <Fact label="Scope" value={egress?.warp_scope === "tun" ? "Full TUN" : "App-only"} hint="egress mode" />
                <Fact label="Proxy" value={`:${state?.services.proxy_port ?? 41987}`} hint="loopback lane" />
                <Fact
                  label="Strict"
                  value={lane?.strict_mode ? "Fail-closed" : "Resilient"}
                  hint={lane?.strict_mode ? "no direct fallback" : "direct fallback allowed"}
                />
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/[0.05] bg-white/[0.015] px-3 py-2">
                <div className="min-w-0">
                  <div className="text-[10px] text-zinc-500">
                    {mode === "custom"
                      ? egress?.custom_current_node
                      : mode === "tor"
                        ? egress?.tor_target
                        : "WireGuard / IPv6"}
                  </div>
                  <div className="truncate font-mono text-[9px] text-zinc-700">
                    {connected ? "tunnel healthy" : mode === "tor" ? (egress?.tor_active ? "circuit healthy" : "circuit down") : "tunnel down"}
                  </div>
                </div>
                <StatusPill tone={connected ? "ok" : "bad"}>{connected ? "Live" : "Down"}</StatusPill>
              </div>
            </div>
          </Card>

          <Card>
            <div className="border-b border-white/[0.05] px-4 py-3">
              <div className="flex items-center gap-1.5">
                <Link2 className="size-3.5 text-zinc-500" />
                <span className="text-[12px] font-semibold text-zinc-200">Pinned edge</span>
              </div>
              <p className="mt-0.5 text-[10px] leading-relaxed text-zinc-600">
                Pin a specific Cloudflare AAAA node, or let the proxy rotate randomly.
              </p>
            </div>
            <div className="space-y-2.5 p-4">
              <Select
                value={overrideValue}
                onValueChange={(value) =>
                  void run("edgeOverride", () => callApi("set_edge_override", value), {
                    loading: "Pinning edge…",
                  })
                }
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {overrideOptions.map((value) => (
                    <SelectItem key={value} value={value}>
                      {value === "auto" ? "Auto-random (recommended)" : value}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  className="flex-1"
                  loading={pending.rerollEdge}
                  onClick={() =>
                    void run("rerollEdge", () => callApi("reroll_edge"), {
                      loading: "Re-rolling edge…",
                    })
                  }
                >
                  <Sparkles />
                  Re-roll now
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  loading={pending.refreshPool}
                  onClick={() =>
                    void run("refreshPool", () => callApi("refresh_edge_pool"), {
                      loading: "Resolving edges…",
                    })
                  }
                >
                  Refresh pool
                </Button>
              </div>
              <div className="max-h-[150px] space-y-1 overflow-y-auto rounded-lg border border-white/[0.05] bg-black/25 p-1.5">
                {pool.length ? (
                  pool.map((edge) => (
                    <button
                      key={edge}
                      type="button"
                      onClick={() => void copy(edge)}
                      className={cn(
                        "flex w-full items-center justify-between rounded-md px-2 py-1 font-mono text-[9.5px] transition-colors hover:bg-white/[0.04]",
                        lane?.pinned_edge === edge ? "bg-indigo-400/[0.07] text-indigo-200" : "text-zinc-500",
                      )}
                    >
                      <span className="truncate">{edge}</span>
                      {lane?.pinned_edge === edge ? <RadioTower className="size-3 text-indigo-300" /> : null}
                    </button>
                  ))
                ) : (
                  <div className="px-2 py-3 text-center text-[10px] text-zinc-700">
                    Edge pool is empty. Press resolve edges.
                  </div>
                )}
              </div>
            </div>
          </Card>
        </div>
      </div>

      <SectionLabel className="mt-6">How a rotation works</SectionLabel>
      <div className="grid gap-2.5 md:grid-cols-3">
        {[
          {
            icon: ShieldCheck,
            step: "01",
            title: "Quota detected",
            body: "Zen Guard tails the OpenCode log for a free-limit event and confirms it is recent and upstream.",
          },
          {
            icon: Network,
            step: "02",
            title: "Fresh identity",
            body: "Keeper renews the WireGuard keys and reconnects, confirming a brand-new public IPv6 /64.",
          },
          {
            icon: Sparkles,
            step: "03",
            title: "Session continues",
            body: "Client-side lockouts are cleared, the desktop service re-wires, and “continue” resumes your chat.",
          },
        ].map((item) => (
          <Card key={item.step} className="group relative overflow-hidden p-4">
            <div className="absolute right-3 top-3 font-mono text-[10px] text-zinc-800">{item.step}</div>
            <span className="flex size-8 items-center justify-center rounded-lg border border-white/[0.07] bg-indigo-400/[0.06] text-indigo-300">
              <item.icon className="size-4" />
            </span>
            <div className="mt-3 text-[12px] font-medium text-zinc-200">{item.title}</div>
            <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">{item.body}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
