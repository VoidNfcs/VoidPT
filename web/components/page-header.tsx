import * as React from "react";

import { cn } from "@/lib/utils";

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  className,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  actions?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "mb-5 flex flex-col gap-3 border-b border-white/[0.055] pb-5 md:flex-row md:items-end md:justify-between",
        className,
      )}
    >
      <div className="min-w-0">
        <div className="mb-1.5 text-[9.5px] font-semibold uppercase tracking-[0.18em] text-indigo-300/70">
          {eyebrow}
        </div>
        <h1 className="text-[22px] font-semibold tracking-[-0.02em] text-zinc-50">{title}</h1>
        {description ? (
          <p className="mt-1 max-w-[640px] text-[12px] leading-relaxed text-zinc-500">
            {description}
          </p>
        ) : null}
      </div>
      {actions ? <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  );
}

export function SectionLabel({
  children,
  className,
  aside,
}: {
  children: React.ReactNode;
  className?: string;
  aside?: React.ReactNode;
}) {
  return (
    <div className={cn("mb-2.5 flex items-center justify-between gap-3", className)}>
      <div className="text-[9.5px] font-semibold uppercase tracking-[0.16em] text-zinc-600">
        {children}
      </div>
      {aside}
    </div>
  );
}

export function InlineCode({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <code
      className={cn(
        "rounded border border-white/[0.07] bg-white/[0.035] px-1.5 py-0.5 font-mono text-[10.5px] text-zinc-400",
        className,
      )}
    >
      {children}
    </code>
  );
}
