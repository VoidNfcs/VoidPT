"use client";

import * as React from "react";
import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";

import { Onboarding } from "@/components/onboarding";
import { AboutPage } from "@/components/pages/about";
import { DiagnosticsPage } from "@/components/pages/diagnostics";
import { LogsPage } from "@/components/pages/logs";
import { OverviewPage } from "@/components/pages/overview";
import { ProtectionPage } from "@/components/pages/protection";
import { RoutingPage } from "@/components/pages/routing";
import { SetupPage } from "@/components/pages/setup";
import { Sidebar } from "@/components/sidebar";
import { Titlebar } from "@/components/titlebar";
import { Button } from "@/components/ui/button";
import { useAppStore, type PageKey } from "@/lib/store";

const PAGES: Record<PageKey, React.ComponentType> = {
  overview: OverviewPage,
  routing: RoutingPage,
  protection: ProtectionPage,
  diagnostics: DiagnosticsPage,
  logs: LogsPage,
  setup: SetupPage,
  about: AboutPage,
};

const SHORTCUTS: PageKey[] = [
  "overview",
  "routing",
  "protection",
  "diagnostics",
  "logs",
  "setup",
  "about",
];

function Splash({ message }: { message: string }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-4 bg-[#050506]">
      <div className="relative flex size-12 items-center justify-center">
        <span className="absolute inset-0 animate-pulse-ring rounded-2xl border border-indigo-400/30" />
        <Loader2 className="size-5 animate-spin text-indigo-300" />
      </div>
      <div className="text-center">
        <div className="text-[12px] font-medium text-zinc-300">{message}</div>
        <div className="mt-1 font-mono text-[9px] uppercase tracking-[0.16em] text-zinc-700">
          VoidPT
        </div>
      </div>
    </div>
  );
}

function ErrorState() {
  const error = useAppStore((s) => s.error);
  const initialize = useAppStore((s) => s.initialize);
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-4 px-6">
      <div className="flex size-12 items-center justify-center rounded-2xl border border-red-400/25 bg-red-400/[0.08]">
        <AlertTriangle className="size-5 text-red-300" />
      </div>
      <div className="max-w-[420px] text-center">
        <div className="text-[13px] font-medium text-zinc-200">Can&apos;t reach the desktop bridge</div>
        <p className="mt-1 text-[11px] leading-relaxed text-zinc-500">
          {error ||
            "The app could not talk to its background process. Start the background app with VoidPT background, launch VoidPT-Desktop.exe, or use the tray icon."}
        </p>
        <Button size="sm" variant="secondary" className="mt-3" onClick={() => void initialize()}>
          <RefreshCw />
          Retry
        </Button>
      </div>
    </div>
  );
}

export function AppShell() {
  const hydrated = useAppStore((s) => s.hydrated);
  const state = useAppStore((s) => s.state);
  const bootstrap = useAppStore((s) => s.bootstrap);
  const error = useAppStore((s) => s.error);
  const page = useAppStore((s) => s.page);
  const setPage = useAppStore((s) => s.setPage);
  const initialize = useAppStore((s) => s.initialize);
  const [onboardingDone, setOnboardingDone] = React.useState(false);

  React.useEffect(() => {
    void initialize();
  }, [initialize]);

  React.useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!event.ctrlKey || event.altKey || event.metaKey) return;
      const index = Number(event.key);
      if (!Number.isInteger(index) || index < 1 || index > SHORTCUTS.length) return;
      event.preventDefault();
      setPage(SHORTCUTS[index - 1]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [setPage]);

  const needsOnboarding =
    !onboardingDone && bootstrap !== null && !bootstrap.onboarding_complete;
  const Page = PAGES[page];

  let content: React.ReactNode;
  if (!hydrated && !state) {
    content = <Splash message="Connecting to the desktop service…" />;
  } else if (!state) {
    content = <ErrorState />;
  } else if (needsOnboarding) {
    content = <Onboarding onDone={() => setOnboardingDone(true)} />;
  } else {
    content = (
      <div className="flex h-full min-h-0 flex-1 overflow-hidden">
        <Sidebar />
        <main className="relative min-w-0 flex-1 overflow-y-auto">
          <div className="pointer-events-none fixed inset-x-0 top-11 z-0 h-40 bg-gradient-to-b from-indigo-500/[0.025] to-transparent" />
          <div className="relative z-10">
            <Page />
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-[#050506]">
      <Titlebar />
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden">{content}</div>
    </div>
  );
}
