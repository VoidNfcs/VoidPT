"use client";

import * as React from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  CircleDot,
  Globe2,
  Loader2,
  Network,
  RadioTower,
  RefreshCw,
  Route,
  ShieldAlert,
  Shuffle,
  Sparkles,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import type { CleanEndpointResult, EgressMode } from "@/lib/types";
import { cn, shortAddress } from "@/lib/utils";
import { StatusDot, StatusPill, toneForHealth } from "@/components/status";

const MODES: {
  id: EgressMode;
  title: string;
  short: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
  badge: string;
  tone: string;
}[] = [
  {
    id: "warp",
    title: "WARP IPv6",
    short: "WARP",
    description: "Rotate fresh Cloudflare /64 prefixes. The default, fastest lane.",
    icon: Globe2,
    badge: "Recommended",
    tone: "from-indigo-500/20 to-sky-500/[0.04]",
  },
  {
    id: "tor",
    title: "Tor network",
    short: "Tor",
    description: "Three-hop circuits for networks that throttle or block WARP.",
    icon: Route,
    badge: "Censorship",
    tone: "from-violet-500/20 to-fuchsia-500/[0.04]",
  },
  {
    id: "custom",
    title: "Custom proxy",
    short: "Proxy",
    description: "Bring your own SOCKS5 or HTTP pool — Clash, V2Ray, Xray.",
    icon: Network,
    badge: "Bring your own",
    tone: "from-emerald-500/20 to-teal-500/[0.04]",
  },
  {
    id: "clean",
    title: "Clean endpoint",
    short: "Clean",
    description: "Pin an alternate WARP endpoint when your ISP blocks the default.",
    icon: RadioTower,
    badge: "ISP blocks",
    tone: "from-amber-500/20 to-orange-500/[0.04]",
  },
];

export function ModeQuickSwitch({ compact = false }: { compact?: boolean }) {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("mode"));
  const active = state?.egress.mode ?? "warp";

  return (
    <div className={cn("grid gap-2", compact ? "grid-cols-4" : "grid-cols-2 sm:grid-cols-4")}>
      {MODES.map((mode) => {
        const Icon = mode.icon;
        const selected = active === mode.id;
        return (
          <button
            key={mode.id}
            type="button"
            disabled={pending}
            onClick={() =>
              void run("mode", () => callApi("set_egress_mode", mode.id), {
                loading: `Switching to ${mode.title}…`,
              })
            }
            className={cn(
              "group relative flex items-center gap-2 rounded-lg border px-2.5 py-2 text-left transition-all duration-200",
              selected
                ? "border-indigo-400/30 bg-indigo-400/[0.08] shadow-[0_0_20px_-8px_rgba(99,102,241,0.5)]"
                : "border-white/[0.06] bg-white/[0.025] hover:border-white/[0.12] hover:bg-white/[0.045]",
            )}
          >
            <Icon
              className={cn(
                "size-3.5 shrink-0",
                selected ? "text-indigo-300" : "text-zinc-600 group-hover:text-zinc-400",
              )}
            />
            <span
              className={cn(
                "truncate text-[11px] font-medium",
                selected ? "text-zinc-100" : "text-zinc-400",
              )}
            >
              {mode.short}
            </span>
            {selected ? <StatusDot tone="busy" className="ml-auto" /> : null}
          </button>
        );
      })}
    </div>
  );
}

function ScopeSelector() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("scope"));
  const scope = state?.egress.warp_scope ?? "tun";

  return (
    <div className="space-y-2">
      <div className="grid grid-cols-2 gap-2">
        {(
          [
            {
              id: "isolated",
              label: "App-Only",
              hint: "Only OpenCode uses WARP",
            },
            {
              id: "tun",
              label: "Full system TUN",
              hint: "All Windows traffic uses WARP",
            },
          ] as const
        ).map((option) => (
          <button
            key={option.id}
            type="button"
            disabled={pending}
            onClick={() =>
              void run("scope", () => callApi("set_warp_scope", option.id), {
                loading: "Applying WARP scope…",
              })
            }
            className={cn(
              "rounded-lg border px-3 py-2 text-left transition-all duration-200",
              scope === option.id
                ? "border-indigo-400/30 bg-indigo-400/[0.07]"
                : "border-white/[0.06] bg-white/[0.02] hover:border-white/[0.12]",
            )}
          >
            <div className="flex items-center justify-between">
              <span className={cn("text-[11.5px] font-medium", scope === option.id ? "text-zinc-100" : "text-zinc-400")}>
                {option.label}
              </span>
              {scope === option.id ? <CircleDot className="size-3 text-indigo-300" /> : null}
            </div>
            <div className="mt-0.5 text-[10px] text-zinc-600">{option.hint}</div>
          </button>
        ))}
      </div>
      <p className="text-[10px] leading-relaxed text-zinc-600">
        App-Only keeps games, Discord and browsers on your normal connection. TUN sends the whole
        system through WARP.
      </p>
    </div>
  );
}

function WarpSettings() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("warp-action"));
  const warp = state?.warp;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] px-3 py-2.5">
        <div className="flex items-center gap-2.5">
          <span
            className={cn(
              "flex size-8 items-center justify-center rounded-lg",
              warp?.connected ? "bg-emerald-400/10" : "bg-red-400/10",
            )}
          >
            {warp?.connected ? (
              <Wifi className="size-4 text-emerald-300" />
            ) : (
              <WifiOff className="size-4 text-red-300" />
            )}
          </span>
          <div>
            <div className="text-[12px] font-medium text-zinc-200">
              {warp?.connected ? "Tunnel connected" : "Tunnel disconnected"}
            </div>
            <div className="font-mono text-[10px] text-zinc-600">
              {warp?.connected
                ? warp.adapter_v6 || warp.status_text
                : warp?.installed
                  ? "Connect to protect OpenCode"
                  : "Cloudflare WARP not installed"}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant={warp?.connected ? "outline" : "default"}
            loading={pending}
            onClick={() =>
              void run(
                "warp-action",
                () => callApi(warp?.connected ? "warp_disconnect" : "warp_connect"),
                { loading: warp?.connected ? "Disconnecting WARP…" : "Connecting WARP…" },
              )
            }
          >
            {warp?.connected ? "Disconnect" : "Connect"}
          </Button>
          <Button
            size="sm"
            variant="outline"
            loading={useAppStore.getState().isPending("warp-repair")}
            onClick={() =>
              void run("warp-repair", () => callApi("repair_warp_connection"), {
                loading: "Renewing WARP session…",
              })
            }
          >
            <RefreshCw />
            Repair
          </Button>
        </div>
      </div>
      <ScopeSelector />
    </div>
  );
}

function TorSettings() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("tor-action"));
  const egress = state?.egress;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] px-3 py-2.5">
        <div className="flex items-center gap-2.5">
          <span
            className={cn(
              "flex size-8 items-center justify-center rounded-lg",
              egress?.tor_active ? "bg-emerald-400/10" : "bg-amber-400/10",
            )}
          >
            <Route className={cn("size-4", egress?.tor_active ? "text-emerald-300" : "text-amber-300")} />
          </span>
          <div>
            <div className="text-[12px] font-medium text-zinc-200">
              {egress?.tor_active ? "Circuit established" : "No Tor circuit"}
            </div>
            <div className="font-mono text-[10px] text-zinc-600">
              {egress?.tor_target || "127.0.0.1:9050"} · {egress?.tor_running ? "portable daemon" : "external / Tor Browser"}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            loading={pending}
            onClick={() =>
              void run("tor-action", () => callApi("toggle_tor_service", !egress?.tor_active), {
                loading: egress?.tor_active ? "Stopping Tor…" : "Starting Tor…",
              })
            }
          >
            {egress?.tor_active ? "Stop daemon" : "Start daemon"}
          </Button>
          <Button
            size="sm"
            variant="default"
            loading={useAppStore.getState().isPending("tor-rotate")}
            onClick={() =>
              void run("tor-rotate", () => callApi("rotate_tor_circuit"), {
                loading: "Building a new circuit…",
              })
            }
          >
            <Shuffle />
            New identity
          </Button>
        </div>
      </div>
      <p className="text-[10px] leading-relaxed text-zinc-600">
        Tor is slower but survives deep packet inspection. If Tor Browser is already running, the
        app detects its SOCKS listener automatically.
      </p>
    </div>
  );
}

function CustomSettings() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("custom-action"));
  const [proxyType, setProxyType] = React.useState<"socks5" | "http">(
    state?.egress.custom_type ?? "socks5",
  );
  const [address, setAddress] = React.useState(state?.egress.custom_proxy ?? "");

  React.useEffect(() => {
    setAddress(state?.egress.custom_proxy ?? "");
    setProxyType(state?.egress.custom_type ?? "socks5");
  }, [state?.egress.custom_proxy, state?.egress.custom_type]);

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row">
        <Select value={proxyType} onValueChange={(value) => setProxyType(value as "socks5" | "http")}>
          <SelectTrigger className="sm:w-[118px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="socks5">SOCKS5</SelectItem>
            <SelectItem value="http">HTTP</SelectItem>
          </SelectContent>
        </Select>
        <Input
          value={address}
          onChange={(event) => setAddress(event.target.value)}
          placeholder="127.0.0.1:10808 — or a pool separated by commas"
          className="flex-1"
        />
        <Button
          variant="default"
          loading={pending}
          onClick={() =>
            void run(
              "custom-action",
              () => callApi("set_egress_mode", "custom", address.trim(), proxyType),
              { loading: "Applying proxy pool…" },
            )
          }
        >
          Apply & route
        </Button>
        <Button
          variant="secondary"
          loading={useAppStore.getState().isPending("custom-next")}
          onClick={() =>
            void run("custom-next", () => callApi("rotate_custom_proxy"), {
              loading: "Cycling proxy node…",
            })
          }
        >
          <Shuffle />
          Next node
        </Button>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] text-zinc-600">
        <span>
          Pool:{" "}
          <span className="font-mono text-zinc-400">
            {state?.egress.custom_current_node || "not configured"}
          </span>
        </span>
        <span>{state?.egress.custom_pool_count ?? 0} node(s) loaded</span>
      </div>
    </div>
  );
}

function CleanSettings() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const [endpoint, setEndpoint] = React.useState(state?.warp.egress_ip || "");
  const [results, setResults] = React.useState<CleanEndpointResult[] | null>(null);
  const [testing, setTesting] = React.useState(false);
  const endpoints = state?.egress.clean_endpoints ?? [];
  const pending = useAppStore((s) => s.isPending("clean-action"));

  React.useEffect(() => {
    if (!endpoint && endpoints.length > 0) setEndpoint(endpoints[0]);
  }, [endpoint, endpoints]);

  const pingTest = async () => {
    setTesting(true);
    try {
      const response = await callApi<{ ok: boolean; endpoints: CleanEndpointResult[] }>(
        "test_clean_endpoints",
      );
      const sorted = [...(response.endpoints ?? [])].sort(
        (a, b) => (a.latency ?? 9999) - (b.latency ?? 9999),
      );
      setResults(sorted);
      toast.success(`Benchmarked ${sorted.length} endpoints.`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Ping test failed.");
    } finally {
      setTesting(false);
    }
  };

  const best = results?.find((item) => typeof item.latency === "number");

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row">
        <Select value={endpoint} onValueChange={setEndpoint}>
          <SelectTrigger className="flex-1">
            <SelectValue placeholder="Select a clean endpoint" />
          </SelectTrigger>
          <SelectContent>
            {endpoints.map((item) => (
              <SelectItem key={item} value={item}>
                {item}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button variant="secondary" loading={testing} onClick={() => void pingTest()}>
          <RadioTower />
          Ping test
        </Button>
        <Button
          loading={pending}
          onClick={() =>
            void run("clean-action", () => callApi("set_clean_endpoint", endpoint), {
              loading: "Applying endpoint…",
            })
          }
        >
          Apply endpoint
        </Button>
        <Button
          variant="success"
          loading={useAppStore.getState().isPending("clean-heal")}
          onClick={() =>
            void run("clean-heal", () => callApi("auto_heal_endpoint"), {
              loading: "Testing endpoints…",
            })
          }
        >
          <Sparkles />
          Auto-heal
        </Button>
        <Button
          variant="outline"
          loading={useAppStore.getState().isPending("clean-reset")}
          onClick={() =>
            void run("clean-reset", () => callApi("reset_clean_endpoint"), {
              loading: "Restoring default endpoint…",
            })
          }
        >
          Reset
        </Button>
      </div>

      {results ? (
        <div className="max-h-[148px] overflow-y-auto rounded-lg border border-white/[0.06] bg-black/30">
          {results.map((item) => (
            <button
              key={item.endpoint}
              type="button"
              onClick={() => setEndpoint(item.endpoint)}
              className={cn(
                "flex w-full items-center justify-between gap-3 border-b border-white/[0.04] px-3 py-1.5 text-left font-mono text-[10.5px] transition-colors last:border-b-0 hover:bg-white/[0.04]",
                endpoint === item.endpoint && "bg-indigo-400/[0.06]",
              )}
            >
              <span className="text-zinc-400">{item.endpoint}</span>
              <span
                className={cn(
                  "tabular",
                  typeof item.latency === "number"
                    ? item.latency < 80
                      ? "text-emerald-400"
                      : item.latency < 150
                        ? "text-amber-400"
                        : "text-red-400"
                    : "text-zinc-600",
                )}
              >
                {typeof item.latency === "number" ? `${item.latency} ms` : "unreachable"}
              </span>
            </button>
          ))}
        </div>
      ) : null}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] text-zinc-600">
        <span>{endpoints.length} known WireGuard endpoints</span>
        {best ? (
          <span>
            Best: <span className="font-mono text-emerald-400">{best.endpoint}</span> ({best.latency} ms)
          </span>
        ) : (
          <span>Run a ping test to rank endpoints by latency.</span>
        )}
      </div>
    </div>
  );
}

export function RoutingPanel() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("mode"));
  const active = state?.egress.mode ?? "warp";
  const modeMeta = MODES.find((mode) => mode.id === active) ?? MODES[0];

  return (
    <div className="space-y-3">
      <div className="grid gap-2 sm:grid-cols-2">
        {MODES.map((mode) => {
          const Icon = mode.icon;
          const selected = active === mode.id;
          return (
            <button
              key={mode.id}
              type="button"
              disabled={pending}
              onClick={() =>
                void run("mode", () => callApi("set_egress_mode", mode.id), {
                  loading: `Switching to ${mode.title}…`,
                })
              }
              className={cn(
                "group relative overflow-hidden rounded-xl border p-3.5 text-left transition-all duration-300",
                selected
                  ? "border-indigo-400/30 bg-[#0b0b10] shadow-[0_0_0_1px_rgba(129,140,248,0.08),0_16px_40px_-24px_rgba(99,102,241,0.6)]"
                  : "border-white/[0.06] bg-white/[0.018] hover:border-white/[0.12] hover:bg-white/[0.035]",
              )}
            >
              <div
                className={cn(
                  "pointer-events-none absolute inset-0 bg-gradient-to-br opacity-0 transition-opacity duration-500",
                  mode.tone,
                  selected && "opacity-100",
                )}
              />
              <div className="relative flex items-start justify-between gap-2">
                <span
                  className={cn(
                    "flex size-8 items-center justify-center rounded-lg border",
                    selected
                      ? "border-indigo-400/25 bg-indigo-400/10 text-indigo-300"
                      : "border-white/[0.07] bg-white/[0.035] text-zinc-500",
                  )}
                >
                  <Icon className="size-4" />
                </span>
                <div className="flex items-center gap-1.5">
                  {selected ? (
                    <Badge variant="brand" dot>
                      Active
                    </Badge>
                  ) : (
                    <Badge variant="secondary">{mode.badge}</Badge>
                  )}
                </div>
              </div>
              <div className="relative mt-2.5">
                <div className="flex items-center gap-1 text-[12px] font-medium text-zinc-200">
                  {mode.title}
                  <ArrowRight className="size-3 -translate-x-1 opacity-0 transition-all group-hover:translate-x-0 group-hover:opacity-60" />
                </div>
                <p className="mt-0.5 text-[10.5px] leading-relaxed text-zinc-600">
                  {mode.description}
                </p>
              </div>
            </button>
          );
        })}
      </div>

      <div className="rounded-xl border border-white/[0.06] bg-black/20 p-3.5">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-semibold uppercase tracking-[0.14em] text-zinc-500">
              {modeMeta.title} settings
            </span>
            <StatusPill
              tone={
                active === "warp" || active === "clean"
                  ? state?.warp.connected
                    ? "ok"
                    : "bad"
                  : active === "tor"
                    ? state?.egress.tor_active
                      ? "ok"
                      : "warn"
                    : "ok"
              }
            >
              {active === "tor"
                ? state?.egress.tor_active
                  ? "Circuit live"
                  : "Not running"
                : active === "custom"
                  ? "Pool loaded"
                  : state?.warp.connected
                    ? "Connected"
                    : "Disconnected"}
            </StatusPill>
          </div>
          <span className="max-w-[320px] truncate font-mono text-[9.5px] text-zinc-700">
            {state?.warp.egress_prefix || state?.warp.adapter_v6 || "waiting for egress"}
          </span>
        </div>
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={active}
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
          >
            {active === "warp" ? <WarpSettings /> : null}
            {active === "tor" ? <TorSettings /> : null}
            {active === "custom" ? <CustomSettings /> : null}
            {active === "clean" ? <CleanSettings /> : null}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
