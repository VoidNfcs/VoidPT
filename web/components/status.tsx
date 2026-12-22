import * as React from "react";

import { cn } from "@/lib/utils";

export type Tone = "ok" | "warn" | "bad" | "info" | "idle" | "busy";

const TONE_CLASSES: Record<Tone, { dot: string; text: string; bg: string; border: string }> = {
  ok: {
    dot: "bg-emerald-400",
    text: "text-emerald-300",
    bg: "bg-emerald-400/[0.08]",
    border: "border-emerald-400/20",
  },
  warn: {
    dot: "bg-amber-400",
    text: "text-amber-300",
    bg: "bg-amber-400/[0.08]",
    border: "border-amber-400/20",
  },
  bad: {
    dot: "bg-red-400",
    text: "text-red-300",
    bg: "bg-red-400/[0.08]",
    border: "border-red-400/20",
  },
  info: {
    dot: "bg-sky-400",
    text: "text-sky-300",
    bg: "bg-sky-400/[0.08]",
    border: "border-sky-400/20",
  },
  idle: {
    dot: "bg-zinc-500",
    text: "text-zinc-400",
    bg: "bg-white/[0.04]",
    border: "border-white/[0.08]",
  },
  busy: {
    dot: "bg-indigo-400",
    text: "text-indigo-300",
    bg: "bg-indigo-400/[0.08]",
    border: "border-indigo-400/20",
  },
};

export function toneForHealth(status?: string | null): Tone {
  switch (status) {
    case "ok":
      return "ok";
    case "warn":
      return "warn";
    case "bad":
      return "bad";
    case "busy":
      return "busy";
    default:
      return "idle";
  }
}

export function StatusDot({
  tone = "idle",
  pulse = false,
  className,
}: {
  tone?: Tone;
  pulse?: boolean;
  className?: string;
}) {
  return (
    <span className={cn("relative flex size-1.5 shrink-0", className)}>
      {pulse ? (
        <span
          className={cn(
            "absolute inline-flex size-full animate-ping rounded-full opacity-60",
            TONE_CLASSES[tone].dot,
          )}
        />
      ) : null}
      <span className={cn("relative inline-flex size-1.5 rounded-full", TONE_CLASSES[tone].dot)} />
    </span>
  );
}

export function StatusPill({
  tone = "idle",
  children,
  pulse = false,
  className,
}: {
  tone?: Tone;
  children: React.ReactNode;
  pulse?: boolean;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[10px] font-medium",
        TONE_CLASSES[tone].border,
        TONE_CLASSES[tone].bg,
        TONE_CLASSES[tone].text,
        className,
      )}
    >
      <StatusDot tone={tone} pulse={pulse} />
      {children}
    </span>
  );
}

export function toneClasses(tone: Tone) {
  return TONE_CLASSES[tone];
}
