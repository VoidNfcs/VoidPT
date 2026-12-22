"use client";

import * as React from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  Check,
  ChevronRight,
  Download,
  Globe2,
  Loader2,
  PackageCheck,
  ShieldCheck,
  Sparkles,
  Terminal,
  Wrench,
} from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import type { BootstrapState } from "@/lib/types";
import { cn } from "@/lib/utils";

const STEP_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  core: PackageCheck,
  opencode: Terminal,
  warp: Globe2,
  configure: Wrench,
};

type Phase = "welcome" | "installing" | "ready";

export function Onboarding({ onDone }: { onDone: () => void }) {
  const bootstrap = useAppStore((s) => s.bootstrap);
  const refreshBootstrap = useAppStore((s) => s.refreshBootstrap);
  const [phase, setPhase] = React.useState<Phase>("welcome");
  const [activeStep, setActiveStep] = React.useState<string | null>(null);
  const [completed, setCompleted] = React.useState<string[]>([]);
  const [failure, setFailure] = React.useState<string | null>(null);
  const [finishing, setFinishing] = React.useState(false);
  const [local, setLocal] = React.useState<BootstrapState | null>(null);

  const data = local ?? bootstrap;
  const steps = data?.steps ?? [];
  const readyFromStart = steps.filter((step) => step.state === "ready").length;
  const readyCount = Math.min(steps.length, readyFromStart + completed.length);

  React.useEffect(() => {
    if (phase !== "welcome" && bootstrap) setLocal((previous) => previous ?? bootstrap);
  }, [bootstrap, phase]);

  const open = (url: string) => void callApi("open_external_url", url).catch(() => undefined);

  const installAll = async () => {
    setPhase("installing");
    setFailure(null);
    const current = (await refreshBootstrap()) ?? data;
    const pendingSteps = (current?.steps ?? []).filter((step) => step.state !== "ready");
    if (pendingSteps.length === 0) {
      await finish();
      return;
    }
    for (const step of pendingSteps) {
      setActiveStep(step.id);
      try {
        const result = await callApi<{ ok: boolean; message: string }>(
          "bootstrap_run_step",
          step.id,
        );
        if (!result?.ok) {
          setFailure(result?.message || `Could not install ${step.title}.`);
          setActiveStep(null);
          return;
        }
        setCompleted((previous) => [...previous, step.id]);
      } catch (error) {
        setFailure(error instanceof Error ? error.message : String(error));
        setActiveStep(null);
        return;
      }
    }
    setActiveStep(null);
    await refreshBootstrap();
    setPhase("ready");
  };

  const finish = async () => {
    setFinishing(true);
    try {
      await callApi("complete_onboarding");
      await refreshBootstrap();
      onDone();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not finish onboarding.");
    } finally {
      setFinishing(false);
    }
  };

  const allReady = (data?.steps ?? []).every((step) => step.state === "ready") && completed.length > 0;
  const progress = steps.length ? Math.round((readyCount / steps.length) * 100) : 0;

  return (
    <div className="relative flex h-full w-full flex-col overflow-hidden bg-[#050506]">
      <div className="pointer-events-none absolute inset-0 grid-fade opacity-50" />
      <div className="pointer-events-none absolute -top-40 left-1/2 size-[640px] -translate-x-1/2 rounded-full bg-indigo-500/[0.13] blur-[120px]" />
      <div className="pointer-events-none absolute -bottom-52 right-0 size-[520px] rounded-full bg-sky-500/[0.07] blur-[110px]" />
      <div className="pointer-events-none absolute inset-0 app-noise" />

      <div className="relative z-10 flex flex-1 items-center justify-center px-6 py-8">
        <div className="w-full max-w-[860px]">
          <AnimatePresence mode="wait" initial={false}>
            {phase === "welcome" ? (
              <motion.div
                key="welcome"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -12 }}
                transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                className="grid gap-8 lg:grid-cols-[1.05fr_0.95fr] lg:items-center"
              >
                <div>
                  <div className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/20 bg-indigo-400/[0.06] px-2.5 py-1 text-[9.5px] font-medium uppercase tracking-[0.14em] text-indigo-300/90">
                    <Sparkles className="size-2.5" />
                    Welcome
                  </div>
                  <h1 className="mt-4 text-balance text-[38px] font-semibold leading-[1.08] tracking-[-0.035em] text-zinc-50">
                    Your OpenCode,
                    <br />
                    <span className="animated-gradient-text">without the limit.</span>
                  </h1>
                  <p className="mt-3 max-w-[440px] text-pretty text-[12.5px] leading-relaxed text-zinc-500">
                    This app keeps a protected route open for OpenCode and rotates your network
                    identity the moment you hit the free limit. Sessions resume automatically — you
                    just keep working.
                  </p>

                  <div className="mt-6 flex flex-wrap items-center gap-2.5">
                    <Button size="lg" onClick={() => void installAll()} className="group">
                      <Download />
                      Get started
                      <ArrowRight className="transition-transform group-hover:translate-x-0.5" />
                    </Button>
                    <Button
                      size="lg"
                      variant="ghost"
                      onClick={() => {
                        setPhase("installing");
                        void finish();
                      }}
                    >
                      Skip setup
                      <ChevronRight />
                    </Button>
                  </div>

                  <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[9.5px] text-zinc-600">
                    <span className="inline-flex items-center gap-1.5">
                      <ShieldCheck className="size-3 text-emerald-400/60" />
                      Local-only · no telemetry
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Check className="size-3 text-emerald-400/60" />
                      Installs missing resources
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Check className="size-3 text-emerald-400/60" />
                      MIT licensed
                    </span>
                  </div>
                </div>

                <div className="relative">
                  <div className="panel relative overflow-hidden p-4">
                    <div className="flex items-center justify-between border-b border-white/[0.05] pb-3">
                      <div>
                        <div className="text-[11px] font-semibold text-zinc-200">
                          What gets installed
                        </div>
                        <p className="mt-0.5 text-[9.5px] text-zinc-600">
                          Detected on this PC automatically.
                        </p>
                      </div>
                      <span className="rounded-md border border-white/[0.07] bg-white/[0.03] px-1.5 py-0.5 font-mono text-[8.5px] text-zinc-600">
                        {readyFromStart}/{steps.length || 4} ready
                      </span>
                    </div>
                    <div className="mt-2.5 space-y-1">
                      {steps.map((step) => {
                        const Icon = STEP_ICONS[step.id] ?? PackageCheck;
                        const ready = step.state === "ready";
                        return (
                          <div
                            key={step.id}
                            className="flex items-center gap-2.5 rounded-lg px-2 py-2 transition-colors hover:bg-white/[0.025]"
                          >
                            <span
                              className={cn(
                                "flex size-7 shrink-0 items-center justify-center rounded-md border",
                                ready
                                  ? "border-emerald-400/20 bg-emerald-400/[0.07] text-emerald-300"
                                  : "border-white/[0.07] bg-white/[0.03] text-zinc-500",
                              )}
                            >
                              <Icon className="size-3.5" />
                            </span>
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-[11px] font-medium text-zinc-300">
                                {step.title}
                              </div>
                              <div className="truncate text-[9.5px] text-zinc-600">
                                {step.detail || step.description}
                              </div>
                            </div>
                            {ready ? (
                              <span className="flex size-4 items-center justify-center rounded-full bg-emerald-400/15">
                                <Check className="size-2.5 text-emerald-400" strokeWidth={3} />
                              </span>
                            ) : (
                              <span className="font-mono text-[8.5px] uppercase tracking-wider text-amber-400/80">
                                install
                              </span>
                            )}
                          </div>
                        );
                      })}
                    </div>
                    <div className="mt-3 rounded-lg border border-white/[0.05] bg-white/[0.015] px-2.5 py-2">
                      <div className="flex items-center gap-2">
                        <span className="size-1.5 animate-pulse rounded-full bg-indigo-400" />
                        <span className="text-[9.5px] text-zinc-600">
                          Windows may ask for admin approval once during setup.
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            ) : null}

            {phase === "installing" ? (
              <motion.div
                key="installing"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -12 }}
                transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                className="mx-auto max-w-[560px]"
              >
                <div className="text-center">
                  <div className="mx-auto flex size-14 items-center justify-center rounded-2xl border border-indigo-400/20 bg-indigo-400/[0.08] text-indigo-300 glow-indigo">
                    {activeStep ? (
                      <Loader2 className="size-6 animate-spin" />
                    ) : allReady ? (
                      <Check className="size-6" />
                    ) : (
                      <Sparkles className="size-6" />
                    )}
                  </div>
                  <h2 className="mt-4 text-[24px] font-semibold tracking-[-0.025em] text-zinc-50">
                    {allReady ? "Everything is ready." : "Preparing your control center"}
                  </h2>
                  <p className="mt-1 text-[11.5px] leading-relaxed text-zinc-500">
                    {allReady
                      ? "All resources are deployed. You can enter the dashboard now."
                      : "Installing and verifying the resources OpenCode needs. This only takes a moment."}
                  </p>
                </div>

                <div className="panel mt-6 overflow-hidden p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <span className="text-[10px] font-medium uppercase tracking-[0.14em] text-zinc-600">
                      Progress
                    </span>
                    <span className="font-mono text-[10px] text-zinc-500">{progress}%</span>
                  </div>
                  <Progress value={progress} />
                  <div className="mt-4 space-y-1">
                    {steps.map((step) => {
                      const Icon = STEP_ICONS[step.id] ?? PackageCheck;
                      const done = step.state === "ready" || completed.includes(step.id);
                      const busy = activeStep === step.id;
                      return (
                        <div
                          key={step.id}
                          className={cn(
                            "flex items-center gap-2.5 rounded-lg border px-2.5 py-2 transition-colors",
                            busy
                              ? "border-indigo-400/25 bg-indigo-400/[0.06]"
                              : done
                                ? "border-transparent"
                                : "border-transparent opacity-70",
                          )}
                        >
                          <span
                            className={cn(
                              "flex size-7 shrink-0 items-center justify-center rounded-md",
                              done
                                ? "bg-emerald-400/10 text-emerald-300"
                                : busy
                                  ? "bg-indigo-400/10 text-indigo-300"
                                  : "bg-white/[0.035] text-zinc-600",
                            )}
                          >
                            {done ? (
                              <Check className="size-3.5" strokeWidth={2.6} />
                            ) : busy ? (
                              <Loader2 className="size-3.5 animate-spin" />
                            ) : (
                              <Icon className="size-3.5" />
                            )}
                          </span>
                          <div className="min-w-0 flex-1">
                            <div
                              className={cn(
                                "truncate text-[11px] font-medium",
                                done ? "text-zinc-300" : busy ? "text-zinc-100" : "text-zinc-500",
                              )}
                            >
                              {step.title}
                            </div>
                            <div className="truncate text-[9.5px] text-zinc-600">
                              {done
                                ? "Ready"
                                : busy
                                  ? "Installing…"
                                  : step.detail || step.description}
                            </div>
                          </div>
                          {done ? (
                            <span className="font-mono text-[8.5px] uppercase tracking-wider text-emerald-400/70">
                              done
                            </span>
                          ) : null}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {failure ? (
                  <div className="mt-3 rounded-xl border border-red-400/20 bg-red-400/[0.06] px-3 py-2.5">
                    <div className="text-[11px] font-medium text-red-200">Setup needs attention</div>
                    <p className="mt-0.5 text-[10px] leading-relaxed text-red-200/60">{failure}</p>
                    <div className="mt-2 flex gap-2">
                      <Button size="xs" variant="secondary" onClick={() => void installAll()}>
                        Retry
                      </Button>
                      <Button size="xs" variant="ghost" onClick={() => setPhase("ready")}>
                        Continue anyway
                      </Button>
                    </div>
                  </div>
                ) : null}

                <div className="mt-5 flex items-center justify-center gap-2">
                  <Button
                    size="lg"
                    variant="secondary"
                    onClick={() => setPhase("ready")}
                    disabled={Boolean(activeStep)}
                  >
                    Continue
                    <ArrowRight />
                  </Button>
                  {activeStep ? (
                    <span className="text-[9.5px] text-zinc-600">finishing installation…</span>
                  ) : null}
                </div>
              </motion.div>
            ) : null}

            {phase === "ready" ? (
              <motion.div
                key="ready"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -12 }}
                transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
                className="mx-auto max-w-[600px] text-center"
              >
                <div className="mx-auto flex size-16 items-center justify-center rounded-[22px] border border-emerald-400/25 bg-emerald-400/[0.08] text-emerald-300 shadow-[0_0_60px_-18px_rgba(52,211,153,0.6)]">
                  <Check className="size-7" strokeWidth={2.4} />
                </div>
                <h2 className="mt-5 text-[28px] font-semibold tracking-[-0.03em] text-zinc-50">
                  You&apos;re all set.
                </h2>
                <p className="mx-auto mt-2 max-w-[420px] text-[12px] leading-relaxed text-zinc-500">
                  VoidPT is running in the background and will now keep your sessions
                  alive. Launch OpenCode from the dashboard whenever you&apos;re ready.
                </p>

                <div className="mx-auto mt-6 grid max-w-[430px] grid-cols-3 gap-2">
                  {[
                    { label: "Route", value: "Protected" },
                    { label: "Rotation", value: "Automatic" },
                    { label: "Resume", value: "Enabled" },
                  ].map((item) => (
                    <div
                      key={item.label}
                      className="rounded-xl border border-white/[0.06] bg-white/[0.025] px-2 py-2.5"
                    >
                      <div className="text-[8.5px] uppercase tracking-[0.13em] text-zinc-700">
                        {item.label}
                      </div>
                      <div className="mt-1 text-[11px] font-medium text-zinc-200">{item.value}</div>
                    </div>
                  ))}
                </div>

                <div className="mt-7 flex items-center justify-center gap-2.5">
                  <Button size="lg" loading={finishing} onClick={() => void finish()}>
                    Enter control center
                    <ArrowRight />
                  </Button>
                  <Button
                    size="lg"
                    variant="ghost"
                    onClick={() => void open("https://github.com/limoonsdev")}
                  >
                    <Terminal />
                    GitHub
                  </Button>
                </div>

                <p className="mt-4 font-mono text-[9px] uppercase tracking-[0.16em] text-zinc-800">
                  made by limoonsdev
                </p>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
