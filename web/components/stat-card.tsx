import * as React from "react";

import { cn } from "@/lib/utils";
import { Skeleton } from "@/components/ui/skeleton";

export function StatCard({
  icon: Icon,
  label,
  value,
  hint,
  badge,
  onClick,
  mono = true,
  loading = false,
  className,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: React.ReactNode;
  hint?: React.ReactNode;
  badge?: React.ReactNode;
  onClick?: () => void;
  mono?: boolean;
  loading?: boolean;
  className?: string;
}) {
  const Comp = onClick ? "button" : "div";
  return (
    <Comp
      type={onClick ? "button" : undefined}
      onClick={onClick}
      className={cn(
        "panel panel-hover group relative overflow-hidden p-4 text-left",
        onClick && "cursor-pointer",
        className,
      )}
    >
      <div className="pointer-events-none absolute -right-10 -top-12 size-28 rounded-full bg-indigo-500/[0.07] blur-2xl transition-opacity duration-500 group-hover:bg-indigo-500/[0.12]" />
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex size-6 items-center justify-center rounded-md border border-white/[0.06] bg-white/[0.035]">
            <Icon className="size-3 text-zinc-500 transition-colors group-hover:text-zinc-300" />
          </span>
          <span className="text-[10px] font-medium uppercase tracking-[0.1em] text-zinc-600">
            {label}
          </span>
        </div>
        {badge}
      </div>
      <div className="mt-3 min-h-[24px]">
        {loading ? (
          <Skeleton className="h-6 w-3/4" />
        ) : (
          <div
            className={cn(
              "truncate text-[19px] font-semibold tracking-[-0.02em] text-zinc-100",
              mono && "font-mono text-[15px] font-medium tracking-tight",
            )}
          >
            {value}
          </div>
        )}
      </div>
      <div className="mt-1 min-h-[16px] truncate text-[10.5px] text-zinc-600">{hint}</div>
    </Comp>
  );
}
