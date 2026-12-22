"use client";

import * as React from "react";
import { Info } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

export function ControlRow({
  icon: Icon,
  title,
  description,
  checked,
  onCheckedChange,
  badge,
  tooltip,
  disabled,
  loading,
  danger,
  className,
}: {
  icon?: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  checked: boolean;
  onCheckedChange: (value: boolean) => void | Promise<void>;
  badge?: React.ReactNode;
  tooltip?: string;
  disabled?: boolean;
  loading?: boolean;
  danger?: boolean;
  className?: string;
}) {
  const [optimistic, setOptimistic] = React.useState(checked);
  const [internalBusy, setInternalBusy] = React.useState(false);

  React.useEffect(() => {
    setOptimistic(checked);
  }, [checked]);

  const handleChange = async (value: boolean) => {
    setOptimistic(value);
    setInternalBusy(true);
    try {
      await onCheckedChange(value);
    } catch {
      setOptimistic(checked);
    } finally {
      setInternalBusy(false);
    }
  };

  return (
    <div
      className={cn(
        "flex items-center gap-3 border-b border-white/[0.045] px-4 py-3 last:border-b-0",
        className,
      )}
    >
      {Icon ? (
        <span
          className={cn(
            "flex size-8 shrink-0 items-center justify-center rounded-lg border border-white/[0.06] bg-white/[0.03]",
            danger && "border-red-400/15 bg-red-400/[0.05]",
          )}
        >
          <Icon className={cn("size-3.5 text-zinc-500", danger && "text-red-300/80")} />
        </span>
      ) : null}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          <span className="truncate text-[12px] font-medium text-zinc-200">{title}</span>
          {badge}
          {tooltip ? (
            <Tooltip>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  className="text-zinc-700 transition-colors hover:text-zinc-400"
                  aria-label={`About ${title}`}
                >
                  <Info className="size-3" />
                </button>
              </TooltipTrigger>
              <TooltipContent className="max-w-[300px] leading-relaxed">{tooltip}</TooltipContent>
            </Tooltip>
          ) : null}
        </div>
        <p className="truncate text-[10.5px] text-zinc-600">{description}</p>
      </div>
      <Switch
        checked={optimistic}
        disabled={disabled || loading || internalBusy}
        onCheckedChange={(value) => void handleChange(value)}
        aria-label={title}
      />
    </div>
  );
}

export function SettingRow({
  title,
  description,
  children,
  className,
}: {
  title: string;
  description?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col gap-2 border-b border-white/[0.045] px-4 py-3 last:border-b-0 sm:flex-row sm:items-center sm:justify-between",
        className,
      )}
    >
      <div className="min-w-0">
        <div className="text-[12px] font-medium text-zinc-200">{title}</div>
        {description ? (
          <p className="mt-0.5 text-[10.5px] leading-relaxed text-zinc-600">{description}</p>
        ) : null}
      </div>
      <div className="flex shrink-0 items-center gap-2">{children}</div>
    </div>
  );
}

export function MicroBadge({
  children,
  tone = "neutral",
}: {
  children: React.ReactNode;
  tone?: "neutral" | "ok" | "warn" | "bad" | "brand";
}) {
  const variant =
    tone === "ok"
      ? "success"
      : tone === "warn"
        ? "warning"
        : tone === "bad"
          ? "danger"
          : tone === "brand"
            ? "brand"
            : "secondary";
  return (
    <Badge variant={variant} className="px-1.5 py-0 text-[9px] font-medium">
      {children}
    </Badge>
  );
}
