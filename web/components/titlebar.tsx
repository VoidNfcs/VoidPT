"use client";

import * as React from "react";
import { Github, Copy, Minus, Square, X } from "lucide-react";

import { BrandMark, BrandWordmark } from "@/components/brand";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { cn } from "@/lib/utils";

function WindowButton({
  label,
  onClick,
  danger,
  children,
}: {
  label: string;
  onClick: () => void;
  danger?: boolean;
  children: React.ReactNode;
}) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button
          type="button"
          data-no-drag
          aria-label={label}
          onClick={onClick}
          className={cn(
            "no-drag flex size-7 items-center justify-center rounded-md text-zinc-500 transition-colors hover:bg-white/[0.07] hover:text-zinc-200",
            danger && "hover:bg-red-500/90 hover:text-white",
          )}
        >
          {children}
        </button>
      </TooltipTrigger>
      <TooltipContent side="bottom">{label}</TooltipContent>
    </Tooltip>
  );
}

export function Titlebar() {
  const bootstrap = useAppStore((s) => s.bootstrap);
  const state = useAppStore((s) => s.state);
  const [windowInfo, setWindowInfo] = React.useState({
    maximized: false,
    background: false,
  });

  React.useEffect(() => {
    callApi<{ maximized: boolean; background?: boolean }>("get_window_state")
      .then((value) =>
        setWindowInfo({
          maximized: Boolean(value?.maximized),
          background: Boolean(value?.background),
        }),
      )
      .catch(() => undefined);
  }, []);

  const toggleMaximize = React.useCallback(() => {
    callApi<{ maximized: boolean }>("window_toggle_maximize")
      .then((value) =>
        setWindowInfo((current) => ({
          ...current,
          maximized: Boolean(value?.maximized),
        })),
      )
      .catch(() => undefined);
  }, []);

  const onMouseDown = (event: React.MouseEvent<HTMLElement>) => {
    if (event.button !== 0) return;
    const target = event.target as HTMLElement;
    if (target.closest("[data-no-drag]")) return;
    void callApi("window_start_drag").catch(() => undefined);
  };

  const statusTone =
    state?.health.status === "ok"
      ? "bg-emerald-400"
      : state?.health.status === "warn"
        ? "bg-amber-400"
        : state?.health.status === "bad"
          ? "bg-red-400"
          : "bg-zinc-500";

  return (
    <header
      onMouseDown={onMouseDown}
      onDoubleClick={(event) => {
        if (!(event.target as HTMLElement).closest("[data-no-drag]")) toggleMaximize();
      }}
      className="relative z-40 flex h-11 shrink-0 select-none items-center gap-3 border-b border-white/[0.055] bg-[#070708]/90 px-3 backdrop-blur-xl"
    >
      <div className="flex items-center gap-2.5 pl-1">
        <BrandMark size={22} />
        <BrandWordmark />
        <span className="hidden text-[10.5px] text-zinc-600 sm:inline">
          by{" "}
          <button
            type="button"
            data-no-drag
            className="no-drag text-zinc-400 underline decoration-zinc-700 underline-offset-2 transition-colors hover:text-zinc-200"
            onClick={() =>
              void callApi("open_external_url", "https://github.com/limoonsdev").catch(
                () => undefined,
              )
            }
          >
            limoonsdev
          </button>
        </span>
      </div>

      <div className="flex-1" />

      <div
        data-no-drag
        className="no-drag hidden items-center gap-2 rounded-md border border-white/[0.06] bg-white/[0.03] px-2 py-1 md:flex"
      >
        <span className={cn("size-1.5 rounded-full", statusTone)} />
        <span className="max-w-[190px] truncate font-mono text-[9.5px] uppercase tracking-[0.12em] text-zinc-500">
          {state?.warp.rotating
            ? "Rotating identity"
            : state?.health.title ?? "Initializing"}
        </span>
        {bootstrap?.version ? (
          <span className="border-l border-white/[0.07] pl-2 font-mono text-[9.5px] text-zinc-600">
            {bootstrap.version}
          </span>
        ) : null}
      </div>

      <div className="flex items-center gap-0.5" data-no-drag>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="iconSm"
              className="no-drag"
              aria-label="GitHub — limoonsdev"
              onClick={() =>
                void callApi("open_external_url", "https://github.com/limoonsdev").catch(
                  () => undefined,
                )
              }
            >
              <Github className="size-3.5" />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="bottom">github.com/limoonsdev</TooltipContent>
        </Tooltip>

        <div className="mx-1 h-4 w-px bg-white/[0.07]" />

        {windowInfo.background ? (
          <span
            className="rounded-md border border-indigo-400/20 bg-indigo-400/[0.08] px-2 py-1 font-mono text-[9.5px] uppercase tracking-[0.12em] text-indigo-300"
            title="Tray background app - close the tab whenever you like; the dashboard keeps running."
          >
            Background
          </span>
        ) : (
          <>
            <WindowButton label="Minimize" onClick={() => void callApi("window_minimize").catch(() => undefined)}>
              <Minus className="size-3.5" />
            </WindowButton>
            <WindowButton label={windowInfo.maximized ? "Restore" : "Maximize"} onClick={toggleMaximize}>
              {windowInfo.maximized ? <Copy className="size-3" /> : <Square className="size-3" />}
            </WindowButton>
            <WindowButton label="Close" danger onClick={() => void callApi("window_close").catch(() => undefined)}>
              <X className="size-3.5" />
            </WindowButton>
          </>
        )}
      </div>
    </header>
  );
}
