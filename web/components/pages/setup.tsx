"use client";

import * as React from "react";
import {
  ArrowUpRight,
  Check,
  CheckCircle2,
  Download,
  FolderOpen,
  Globe2,
  HardDriveDownload,
  PackageCheck,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Terminal,
  Wrench,
  XCircle,
} from "lucide-react";

import { PageHeader, SectionLabel, InlineCode } from "@/components/page-header";
import { StatusPill } from "@/components/status";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn } from "@/lib/utils";

const STEP_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  core: PackageCheck,
  opencode: Terminal,
  warp: Globe2,
  configure: Wrench,
};

export function SetupPage() {
  const bootstrap = useAppStore((s) => s.bootstrap);
  const refreshBootstrap = useAppStore((s) => s.refreshBootstrap);
  const run = useAppStore((s) => s.run);
  const pending = useAppStore((s) => s.pending);

  const steps = bootstrap?.steps ?? [];
  const readySteps = steps.filter((step) => step.state === "ready").length;
  const progress = steps.length ? Math.round((readySteps / steps.length) * 100) : 0;
  const env = bootstrap?.environment;

  const installStep = (id: string) =>
    run(
      `bootstrap:${id}`,
      async () => {
        const result = await callApi<{ ok: boolean; message: string }>("bootstrap_run_step", id);
        await refreshBootstrap();
        return result;
      },
      { loading: `Installing ${id}…` },
    );

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Maintenance"
        title="Setup & maintenance"
        description="Everything the app needs to run is installed on this PC. Re-run any step to repair a missing dependency."
        actions={
          <>
            <StatusPill tone={bootstrap?.ready ? "ok" : "warn"}>
              {bootstrap?.ready ? "All resources ready" : "Setup required"}
            </StatusPill>
            <Button
              size="sm"
              variant="secondary"
              loading={pending["repair-all"]}
              onClick={() =>
                void run(
                  "repair-all",
                  async () => {
                    const result = await callApi<{ ok: boolean; message: string }>(
                      "install_or_repair",
                    );
                    await refreshBootstrap();
                    return result;
                  },
                  { loading: "Installing and repairing…" },
                )
              }
            >
              <Sparkles />
              Install / repair all
            </Button>
          </>
        }
      />

      <Card className="overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-white/[0.05] px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="text-[12px] font-semibold text-zinc-200">Resource readiness</div>
            <p className="mt-0.5 text-[10.5px] text-zinc-600">
              {readySteps} of {steps.length || 4} required resources deployed
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="font-mono text-[11px] text-zinc-400">{progress}%</span>
            <div className="w-32">
              <Progress value={progress} />
            </div>
          </div>
        </div>
        <div className="grid gap-2 p-4 md:grid-cols-2">
          {steps.map((step) => {
            const Icon = STEP_ICONS[step.id] ?? PackageCheck;
            const ready = step.state === "ready";
            const busy = pending[`bootstrap:${step.id}`];
            return (
              <div
                key={step.id}
                className={cn(
                  "group relative flex items-start gap-3 rounded-xl border p-3.5 transition-colors",
                  ready
                    ? "border-emerald-400/15 bg-emerald-400/[0.035]"
                    : "border-amber-400/20 bg-amber-400/[0.04]",
                )}
              >
                <span
                  className={cn(
                    "flex size-9 shrink-0 items-center justify-center rounded-lg border",
                    ready
                      ? "border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300"
                      : "border-amber-400/20 bg-amber-400/[0.08] text-amber-300",
                  )}
                >
                  <Icon className="size-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[12px] font-medium text-zinc-200">{step.title}</span>
                    {ready ? (
                      <Check className="size-3 text-emerald-400" />
                    ) : (
                      <ShieldAlert className="size-3 text-amber-400" />
                    )}
                  </div>
                  <p className="mt-0.5 text-[10.5px] leading-relaxed text-zinc-600">
                    {step.description}
                  </p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <span className="font-mono text-[9.5px] text-zinc-700">
                      {step.detail || (ready ? "Ready" : "Not detected")}
                    </span>
                    {!ready ? (
                      <Button
                        size="xs"
                        variant="secondary"
                        className="ml-auto"
                        loading={busy}
                        onClick={() => void installStep(step.id)}
                      >
                        <Download />
                        Install
                      </Button>
                    ) : (
                      <Button
                        size="xs"
                        variant="ghost"
                        className="ml-auto text-zinc-600"
                        loading={busy}
                        onClick={() => void installStep(step.id)}
                      >
                        <RefreshCw />
                        Re-check
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <SectionLabel className="mt-6">Environment</SectionLabel>
      <div className="grid gap-3 xl:grid-cols-[1fr_1fr]">
        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="text-[12px] font-semibold text-zinc-200">Detected components</div>
            <p className="mt-0.5 text-[10px] text-zinc-600">Resolved each time the app starts.</p>
          </div>
          <div className="divide-y divide-white/[0.045]">
            {[
              { label: "Cloudflare WARP", ok: env?.warp, hint: "warp-cli.exe" },
              { label: "OpenCode CLI", ok: env?.opencode_cli, hint: "opencode.exe" },
              { label: "OpenCode Desktop", ok: env?.opencode_desktop, hint: "desktop app" },
              { label: "Worker scripts", ok: env?.scripts_installed, hint: "keeper + guard + shims" },
              { label: "PATH shims", ok: env?.path_wired, hint: "opencode / ouc commands" },
              { label: "Keeper task", ok: env?.keeper_task, hint: "scheduled task" },
              { label: "Guard task", ok: env?.guard_task, hint: "scheduled task" },
              { label: "Desktop proxy wiring", ok: env?.desktop_wired, hint: "loopback lane" },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-2.5 px-4 py-2.5">
                {item.ok ? (
                  <CheckCircle2 className="size-3.5 text-emerald-400/80" />
                ) : (
                  <XCircle className="size-3.5 text-red-400/70" />
                )}
                <span className="min-w-0 flex-1 truncate text-[11px] text-zinc-300">{item.label}</span>
                <span className="font-mono text-[9.5px] text-zinc-700">{item.hint}</span>
              </div>
            ))}
          </div>
        </Card>

        <div className="space-y-3">
          <Card className="overflow-hidden">
            <div className="border-b border-white/[0.05] px-4 py-3">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <HardDriveDownload className="size-3.5 text-zinc-500" />
                Installation
              </div>
              <p className="mt-0.5 text-[10px] text-zinc-600">
                Where the app keeps its data, workers and installers.
              </p>
            </div>
            <div className="space-y-2.5 p-4">
              <div>
                <div className="text-[9px] uppercase tracking-[0.13em] text-zinc-700">Install directory</div>
                <div className="mt-1 flex items-center gap-2 rounded-lg border border-white/[0.06] bg-black/30 px-2.5 py-2">
                  <InlineCode className="min-w-0 flex-1 truncate border-0 bg-transparent p-0 text-[10px]">
                    {bootstrap?.install_dir || "resolving…"}
                  </InlineCode>
                  <Button
                    size="iconSm"
                    variant="ghost"
                    aria-label="Open install folder"
                    onClick={() => void callApi("open_logs_folder").catch(() => undefined)}
                  >
                    <FolderOpen className="size-3.5" />
                  </Button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Version</div>
                  <div className="mt-0.5 font-mono text-[10.5px] text-zinc-400">
                    {bootstrap?.version || "—"}
                  </div>
                </div>
                <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2">
                  <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-700">Privilege</div>
                  <div className="mt-0.5 font-mono text-[10.5px] text-zinc-400">
                    {env?.admin ? "Administrator" : "Standard user"}
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-white/[0.05] px-4 py-3">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
                <Wrench className="size-3.5 text-zinc-500" />
                Manual installers
              </div>
              <p className="mt-0.5 text-[10px] text-zinc-600">
                Prefer to install dependencies yourself? Use these official links.
              </p>
            </div>
            <div className="grid gap-2 p-4 sm:grid-cols-2">
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                onClick={() => void callApi("open_external_url", "https://opencode.ai").catch(() => undefined)}
              >
                <Terminal />
                OpenCode
                <ArrowUpRight className="ml-auto" />
              </Button>
              <Button
                variant="secondary"
                size="sm"
                className="justify-start"
                onClick={() =>
                  void callApi("open_external_url", "https://1.1.1.1").catch(() => undefined)
                }
              >
                <Globe2 />
                Cloudflare WARP
                <ArrowUpRight className="ml-auto" />
              </Button>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-start gap-2.5">
              <Badge variant="brand" className="mt-px">
                Tip
              </Badge>
              <p className="text-[10px] leading-relaxed text-zinc-600">
                Windows may ask for administrator approval during installation. That is expected —
                it registers the background tasks and the firewall rule.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
