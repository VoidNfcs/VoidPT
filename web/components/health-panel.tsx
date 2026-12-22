"use client";

import * as React from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Loader2,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import type { HealthIssue } from "@/lib/types";
import { cn } from "@/lib/utils";
import { StatusPill, toneForHealth } from "@/components/status";

function IssueRow({ issue }: { issue: HealthIssue }) {
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => Boolean(s.pending[`fix:${issue.fix}`]));

  return (
    <div
      className={cn(
        "flex flex-col gap-2 rounded-lg border px-3 py-2.5 sm:flex-row sm:items-center sm:justify-between",
        issue.level === "bad"
          ? "border-red-400/15 bg-red-400/[0.045]"
          : "border-amber-400/15 bg-amber-400/[0.04]",
      )}
    >
      <div className="flex min-w-0 items-start gap-2.5">
        <span
          className={cn(
            "mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-md",
            issue.level === "bad" ? "bg-red-400/10" : "bg-amber-400/10",
          )}
        >
          <AlertTriangle
            className={cn("size-3", issue.level === "bad" ? "text-red-400" : "text-amber-400")}
          />
        </span>
        <div className="min-w-0">
          <div className="text-[11.5px] font-medium text-zinc-200">{issue.title}</div>
          <p className="mt-0.5 text-[10.5px] leading-relaxed text-zinc-500">{issue.detail}</p>
        </div>
      </div>
      {issue.fix ? (
        <Button
          size="sm"
          variant={issue.level === "bad" ? "destructive" : "secondary"}
          className="shrink-0 self-start sm:self-center"
          loading={pending}
          onClick={() =>
            void run(
              `fix:${issue.fix}`,
              () => callApi("fix_issue", issue.fix as string),
              { loading: "Applying fix…" },
            )
          }
        >
          {issue.fix_label || "Fix it"}
        </Button>
      ) : null}
    </div>
  );
}

export function HealthPanel() {
  const state = useAppStore((s) => s.state);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.isPending("fix-all"));
  const [showAll, setShowAll] = React.useState(false);

  const health = state?.health;
  const tone = toneForHealth(health?.status);
  const issues = health?.issues ?? [];
  const visibleIssues = showAll ? issues : issues.slice(0, 3);
  const probe = state?.probe;

  const Icon =
    health?.status === "ok"
      ? ShieldCheck
      : health?.status === "warn"
        ? ShieldAlert
        : health?.status === "bad"
          ? XCircle
          : Loader2;

  const glow =
    tone === "ok"
      ? "from-emerald-500/[0.11] via-transparent to-transparent"
      : tone === "warn"
        ? "from-amber-500/[0.1] via-transparent to-transparent"
        : tone === "bad"
          ? "from-red-500/[0.11] via-transparent to-transparent"
          : "from-indigo-500/[0.1] via-transparent to-transparent";

  const iconRing =
    tone === "ok"
      ? "border-emerald-400/25 bg-emerald-400/[0.09] text-emerald-300"
      : tone === "warn"
        ? "border-amber-400/25 bg-amber-400/[0.09] text-amber-300"
        : tone === "bad"
          ? "border-red-400/25 bg-red-400/[0.09] text-red-300"
          : "border-indigo-400/25 bg-indigo-400/[0.09] text-indigo-300";

  return (
    <div className="panel relative overflow-hidden">
      <div
        className={cn(
          "pointer-events-none absolute inset-0 bg-gradient-to-br opacity-90",
          glow,
        )}
      />
      <div className="pointer-events-none absolute inset-0 grid-fade opacity-40" />
      <div className="relative p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex min-w-0 items-center gap-3.5">
            <div
              className={cn(
                "relative flex size-12 shrink-0 items-center justify-center rounded-2xl border shadow-lg",
                iconRing,
              )}
            >
              <Icon
                className={cn("size-5", health?.status === "busy" && "animate-spin")}
                strokeWidth={1.8}
              />
              {tone === "ok" ? (
                <span className="absolute -right-1 -top-1 flex size-4 items-center justify-center rounded-full border border-[#0b0b0e] bg-emerald-400">
                  <Check className="size-2.5 text-emerald-950" strokeWidth={3} />
                </span>
              ) : null}
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-[16px] font-semibold tracking-[-0.015em] text-zinc-50">
                  {health?.title ?? "Checking system health…"}
                </h2>
                {state?.warp.rotating ? (
                  <StatusPill tone="busy" pulse>
                    Rotating
                  </StatusPill>
                ) : null}
              </div>
              <p className="mt-0.5 max-w-[620px] text-[11.5px] leading-relaxed text-zinc-500">
                {health?.sub ?? "Verifying the local proxy and background workers."}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <StatusPill
              tone={
                probe?.checking
                  ? "busy"
                  : probe?.code === "ok"
                    ? "ok"
                    : probe?.code && probe.code !== "unknown"
                      ? "bad"
                      : "idle"
              }
              pulse={Boolean(probe?.checking)}
            >
              {probe?.checking
                ? "Real test running"
                : probe?.code === "ok"
                  ? `Live probe ${probe.ms ? `${probe.ms} ms` : "OK"}`
                  : probe?.code === "proxy_down"
                    ? "Proxy offline"
                    : probe?.code === "offline"
                      ? "PC offline"
                      : probe?.code === "timeout"
                        ? "Probe timed out"
                        : probe?.code === "upstream"
                          ? "No upstream reply"
                          : "Probe pending"}
            </StatusPill>
            <Button
              size="sm"
              variant="secondary"
              loading={pending}
              onClick={() =>
                void run("fix-all", () => callApi("fix_everything"), {
                  loading: "Repairing everything…",
                })
              }
            >
              <Sparkles />
              Fix everything
            </Button>
          </div>
        </div>

        {issues.length > 0 ? (
          <div className="mt-4 space-y-1.5">
            {visibleIssues.map((issue, index) => (
              <IssueRow key={`${issue.title}-${index}`} issue={issue} />
            ))}
            {issues.length > 3 ? (
              <button
                type="button"
                onClick={() => setShowAll((value) => !value)}
                className="mt-1 text-[10.5px] font-medium text-zinc-500 transition-colors hover:text-zinc-300"
              >
                {showAll ? "Show fewer" : `Show ${issues.length - 3} more issue${issues.length - 3 === 1 ? "" : "s"}`}
              </button>
            ) : null}
          </div>
        ) : (
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-white/[0.055] pt-3 text-[10.5px] text-zinc-600">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="size-3 text-emerald-400/80" />
              Proxy reachable
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="size-3 text-emerald-400/80" />
              WARP tunnel secure
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="size-3 text-emerald-400/80" />
              Auto-rotation armed
            </span>
            <Badge variant="secondary" className="ml-auto hidden font-mono sm:inline-flex">
              port {state?.services.proxy_port ?? "—"}
            </Badge>
          </div>
        )}
      </div>
    </div>
  );
}
