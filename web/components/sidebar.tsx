"use client";

import {
  Activity,
  BookOpen,
  ChevronRight,
  Cpu,
  Github,
  LayoutDashboard,
  ScrollText,
  ShieldCheck,
  Waypoints,
  Wrench,
} from "lucide-react";

import { useAppStore, type PageKey } from "@/lib/store";
import { cn, shortAddress } from "@/lib/utils";

const NAV: {
  group: string;
  items: { key: PageKey; label: string; icon: React.ComponentType<{ className?: string }> }[];
}[] = [
  {
    group: "Control",
    items: [
      { key: "overview", label: "Overview", icon: LayoutDashboard },
      { key: "routing", label: "Routing", icon: Waypoints },
      { key: "protection", label: "Protection", icon: ShieldCheck },
      { key: "diagnostics", label: "Diagnostics", icon: Activity },
    ],
  },
  {
    group: "System",
    items: [
      { key: "logs", label: "Live logs", icon: ScrollText },
      { key: "setup", label: "Setup & maintenance", icon: Wrench },
      { key: "about", label: "About", icon: BookOpen },
    ],
  },
];

function NavItem({
  active,
  label,
  icon: Icon,
  onClick,
  indicator,
}: {
  active: boolean;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  onClick: () => void;
  indicator?: "ok" | "warn" | "bad";
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "group relative flex w-full items-center gap-2.5 rounded-lg px-2.5 py-[7px] text-left text-[12px] font-medium transition-all duration-200",
        active
          ? "bg-white/[0.065] text-zinc-100 shadow-[inset_0_1px_0_rgba(255,255,255,0.045)]"
          : "text-zinc-500 hover:bg-white/[0.035] hover:text-zinc-300",
      )}
    >
      <Icon
        className={cn(
          "size-[15px] shrink-0 transition-colors",
          active ? "text-indigo-300" : "text-zinc-600 group-hover:text-zinc-400",
        )}
      />
      <span className="truncate">{label}</span>
      {indicator ? (
        <span
          className={cn(
            "ml-auto size-1.5 rounded-full",
            indicator === "ok" && "bg-emerald-400",
            indicator === "warn" && "bg-amber-400",
            indicator === "bad" && "bg-red-400",
          )}
        />
      ) : active ? (
        <ChevronRight className="ml-auto size-3 text-zinc-600" />
      ) : null}
    </button>
  );
}

export function Sidebar() {
  const page = useAppStore((s) => s.page);
  const setPage = useAppStore((s) => s.setPage);
  const state = useAppStore((s) => s.state);
  const meta = useAppStore((s) => s.meta);
  const pending = useAppStore((s) => s.pending);

  const issueLevel = state?.health.issues.some((i) => i.level === "bad")
    ? "bad"
    : state?.health.issues.length
      ? "warn"
      : "ok";

  return (
    <aside className="relative z-20 flex w-[218px] shrink-0 flex-col border-r border-white/[0.055] bg-[#070708]/70">
      <div className="flex-1 overflow-y-auto px-2.5 py-4">
        {NAV.map((group, groupIndex) => (
          <div key={group.group} className={cn(groupIndex > 0 && "mt-6")}>
            <div className="mb-1.5 px-2.5 text-[9px] font-semibold uppercase tracking-[0.16em] text-zinc-700">
              {group.group}
            </div>
            <div className="space-y-0.5">
              {group.items.map((item) => (
                <NavItem
                  key={item.key}
                  active={page === item.key}
                  label={item.label}
                  icon={item.icon}
                  onClick={() => setPage(item.key)}
                  indicator={
                    item.key === "diagnostics" && state
                      ? issueLevel
                      : item.key === "logs" && pending["hop"]
                        ? "warn"
                        : undefined
                  }
                />
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="border-t border-white/[0.055] p-2.5">
        <button
          type="button"
          onClick={() => setPage("diagnostics")}
          className="group w-full rounded-xl border border-white/[0.06] bg-white/[0.025] p-3 text-left transition-colors hover:border-white/[0.1] hover:bg-white/[0.04]"
        >
          <div className="flex items-center gap-2">
            <span className="relative flex size-1.5">
              <span
                className={cn(
                  "absolute inline-flex size-full rounded-full opacity-70",
                  state?.health.status === "ok"
                    ? "animate-ping bg-emerald-400"
                    : state?.health.status === "warn"
                      ? "bg-amber-400"
                      : "bg-red-400",
                )}
              />
              <span
                className={cn(
                  "relative inline-flex size-1.5 rounded-full",
                  state?.health.status === "ok"
                    ? "bg-emerald-400"
                    : state?.health.status === "warn"
                      ? "bg-amber-400"
                      : "bg-red-400",
                )}
              />
            </span>
            <span className="text-[10.5px] font-medium text-zinc-300">
              {state?.health.status === "ok"
                ? "Protection active"
                : state?.health.status === "warn"
                  ? "Attention needed"
                  : state?.health.status === "bad"
                    ? "Route offline"
                    : "Connecting…"}
            </span>
          </div>
          <div className="mt-1.5 truncate font-mono text-[9.5px] text-zinc-600">
            {state?.warp.egress_prefix || state?.warp.egress_ip || "no egress yet"}
          </div>
          <div className="mt-2 flex items-center justify-between text-[9.5px] text-zinc-600">
            <span className="truncate">
              {state
                ? `${state.stats.hops} rotation${state.stats.hops === 1 ? "" : "s"} · ${state.stats.db.sessions} chat${state.stats.db.sessions === 1 ? "" : "s"}`
                : "Loading"}
            </span>
            <ChevronRight className="size-3 transition-transform group-hover:translate-x-0.5" />
          </div>
        </button>

        <div className="mt-3 flex items-center justify-between px-1">
          <a
            href="https://github.com/limoonsdev"
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-1.5 text-[9.5px] text-zinc-600 transition-colors hover:text-zinc-300"
          >
            <Github className="size-3" />
            limoonsdev
          </a>
          <span className="flex items-center gap-1 font-mono text-[9px] text-zinc-700">
            <Cpu className="size-2.5" />
            {meta.version}
          </span>
        </div>
      </div>
    </aside>
  );
}
