"use client";

import * as React from "react";
import {
  ArrowDownToLine,
  Copy,
  Eraser,
  FolderOpen,
  Search,
  Terminal,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn } from "@/lib/utils";

type LogTab = "guard" | "keeper" | "opencode" | "proxy" | "blacklist";

const TABS: { id: LogTab; label: string }[] = [
  { id: "guard", label: "Zen Guard" },
  { id: "keeper", label: "Keeper" },
  { id: "opencode", label: "OpenCode" },
  { id: "proxy", label: "Proxy" },
  { id: "blacklist", label: "Blacklist" },
];

function lineTone(line: string) {
  const value = line.toLowerCase();
  if (
    value.includes("error") ||
    value.includes("fail") ||
    value.includes("quota") ||
    value.includes("blocked") ||
    value.includes("reset")
  ) {
    return "text-red-300/80";
  }
  if (value.includes("warn") || value.includes("fallback") || value.includes("retry")) {
    return "text-amber-300/80";
  }
  if (
    value.includes("ok") ||
    value.includes("success") ||
    value.includes("connected") ||
    value.includes("complete") ||
    value.includes("confirmed")
  ) {
    return "text-emerald-300/70";
  }
  return "text-zinc-500";
}

function LogLine({ line, index }: { line: string; index: number }) {
  return (
    <div className="group flex gap-3 rounded px-2 py-px transition-colors hover:bg-white/[0.025]">
      <span className="w-6 shrink-0 select-none text-right font-mono text-[9px] leading-[18px] text-zinc-800">
        {index + 1}
      </span>
      <span className={cn("whitespace-pre-wrap break-all font-mono text-[10.5px] leading-[18px]", lineTone(line))}>
        {line}
      </span>
    </div>
  );
}

export function LogViewer({ compact = false }: { compact?: boolean }) {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const [tab, setTab] = React.useState<LogTab>("guard");
  const [query, setQuery] = React.useState("");
  const [follow, setFollow] = React.useState(true);
  const scrollRef = React.useRef<HTMLDivElement>(null);

  const logs = state?.logs;
  const blacklist = state?.stats.blacklist ?? [];

  const lines = React.useMemo(() => {
    if (tab === "blacklist") {
      return blacklist.map((entry) => `${entry.replace(/::\/64$/, "")}::/64`);
    }
    return logs?.[tab] ?? [];
  }, [blacklist, logs, tab]);

  const filtered = React.useMemo(() => {
    if (!query.trim()) return lines;
    const needle = query.toLowerCase();
    return lines.filter((line) => line.toLowerCase().includes(needle));
  }, [lines, query]);

  React.useEffect(() => {
    if (!follow || !scrollRef.current) return;
    scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [filtered, follow, tab]);

  const copy = async () => {
    const text = filtered.join("\n");
    const result = await callApi<{ ok: boolean; message: string }>("copy_text", text);
    if (result?.ok) toast.success("Log view copied to clipboard.");
    else toast.error(result?.message || "Could not copy.");
  };

  return (
    <div className={cn("flex flex-col", compact ? "h-[286px]" : "h-[min(680px,calc(100vh-250px))]")}>
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3">
        <Tabs value={tab} onValueChange={(value) => setTab(value as LogTab)}>
          <TabsList>
            {TABS.map((item) => (
              <TabsTrigger key={item.id} value={item.id}>
                {item.label}
                {item.id === "blacklist" && blacklist.length > 0 ? (
                  <span className="ml-1 rounded bg-white/[0.08] px-1 font-mono text-[9px] text-zinc-400">
                    {blacklist.length}
                  </span>
                ) : null}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
        <div className="flex items-center gap-1.5">
          {tab !== "blacklist" ? (
            <button
              type="button"
              onClick={() => setFollow((value) => !value)}
              className={cn(
                "inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[10px] transition-colors",
                follow
                  ? "border-emerald-400/20 bg-emerald-400/[0.06] text-emerald-300/90"
                  : "border-white/[0.07] text-zinc-500 hover:text-zinc-300",
              )}
            >
              <ArrowDownToLine className="size-3" />
              Follow
            </button>
          ) : null}
          <div className="relative">
            <Search className="pointer-events-none absolute left-2 top-1/2 size-3 -translate-y-1/2 text-zinc-600" />
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Filter output"
              className="h-7 w-[170px] rounded-md pl-7 text-[10.5px]"
            />
          </div>
          <Button size="iconSm" variant="ghost" aria-label="Copy logs" onClick={() => void copy()}>
            <Copy className="size-3.5" />
          </Button>
          {tab === "blacklist" ? (
            <Button
              size="iconSm"
              variant="ghost"
              aria-label="Clear blacklist"
              loading={useAppStore.getState().isPending("clear-blacklist")}
              onClick={() =>
                void run("clear-blacklist", () => callApi("clear_blacklist"), {
                  loading: "Clearing blacklist…",
                })
              }
            >
              <Eraser className="size-3.5" />
            </Button>
          ) : null}
          <Button
            size="iconSm"
            variant="ghost"
            aria-label="Open data folder"
            onClick={() => void callApi("open_logs_folder").catch(() => undefined)}
          >
            <FolderOpen className="size-3.5" />
          </Button>
        </div>
      </div>

      <div
        ref={scrollRef}
        onScroll={(event) => {
          const target = event.currentTarget;
          const atBottom = target.scrollHeight - target.scrollTop - target.clientHeight < 24;
          if (follow !== atBottom) setFollow(atBottom);
        }}
        className="log-terminal relative flex-1 overflow-y-auto rounded-xl border border-white/[0.06] bg-black/50 p-2"
      >
        {filtered.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
            <Terminal className="size-5 text-zinc-700" />
            <p className="text-[11px] text-zinc-600">
              {query
                ? "No lines match this filter."
                : tab === "blacklist"
                  ? "No burned /64 prefixes. Rotation history is clean."
                  : "No log entries yet. Events will appear here as the workers run."}
            </p>
          </div>
        ) : (
          filtered.map((line, index) => <LogLine key={`${index}-${line.slice(0, 16)}`} line={line} index={index} />)
        )}
      </div>

      <div className="mt-2 flex items-center justify-between px-0.5 text-[9.5px] text-zinc-700">
        <span className="inline-flex items-center gap-1.5">
          <span className="size-1 animate-pulse rounded-full bg-emerald-400/70" />
          live · refresh 5s
        </span>
        <span className="font-mono">
          {filtered.length} line{filtered.length === 1 ? "" : "s"}
          {query ? ` · filter "${query}"` : ""}
        </span>
      </div>
    </div>
  );
}
