"use client";

import * as React from "react";
import { FileText, FolderOpen, Info, ScrollText } from "lucide-react";

import { LogViewer } from "@/components/log-viewer";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";
import { formatBytes } from "@/lib/utils";

export function LogsPage() {
  const state = useAppStore((s) => s.state);
  const stats = state?.stats;

  return (
    <div className="mx-auto max-w-[1240px] px-5 py-5">
      <PageHeader
        eyebrow="Telemetry"
        title="Live logs"
        description="Tail every component in the chain. Lines refresh every five seconds; filter or copy the current view."
        actions={
          <>
            <div className="hidden items-center gap-2 rounded-lg border border-white/[0.06] bg-white/[0.025] px-2.5 py-1.5 sm:flex">
              <FileText className="size-3 text-zinc-600" />
              <span className="font-mono text-[9.5px] text-zinc-600">
                {formatBytes(stats?.log_size_bytes)}
              </span>
            </div>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void callApi("open_logs_folder").catch(() => undefined)}
            >
              <FolderOpen />
              Data folder
            </Button>
          </>
        }
      />

      <Card className="overflow-hidden p-3.5">
        <LogViewer />
      </Card>

      <div className="mt-3 flex flex-wrap items-start gap-2 rounded-xl border border-white/[0.05] bg-white/[0.015] px-3 py-2.5">
        <Info className="mt-px size-3 shrink-0 text-zinc-600" />
        <p className="text-[10px] leading-relaxed text-zinc-600">
          <span className="text-zinc-400">Zen Guard</span> reports quota detections and rotations ·{" "}
          <span className="text-zinc-400">Keeper</span> reports tunnel and proxy events ·{" "}
          <span className="text-zinc-400">OpenCode</span> tails the app log ·{" "}
          <span className="text-zinc-400">Proxy</span> shows per-connection routing decisions.
        </p>
      </div>
    </div>
  );
}
