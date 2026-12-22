"use client";

import * as React from "react";
import {
  ArrowUpRight,
  Boxes,
  Code2,
  Coffee,
  Github,
  Heart,
  Layers,
  Scale,
  ShieldCheck,
  Sparkles,
  Terminal,
} from "lucide-react";

import { BrandMark } from "@/components/brand";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { callApi } from "@/lib/bridge";
import { useAppStore } from "@/lib/store";

const STACK = [
  { name: "Next.js 15", detail: "static export" },
  { name: "React 19", detail: "UI runtime" },
  { name: "Tailwind CSS", detail: "design tokens" },
  { name: "Radix UI", detail: "accessible primitives" },
  { name: "Framer Motion", detail: "transitions" },
  { name: "Zustand", detail: "state" },
  { name: "pywebview", detail: "native shell" },
  { name: "PyInstaller", detail: "single-file build" },
];

export function AboutPage() {
  const meta = useAppStore((s) => s.meta);
  const bootstrap = useAppStore((s) => s.bootstrap);

  const open = (url: string) => void callApi("open_external_url", url).catch(() => undefined);

  return (
    <div className="mx-auto max-w-[1000px] px-5 py-5">
      <PageHeader
        eyebrow="About"
        title="OpenCode with no limit"
        description="A Windows control center that keeps OpenCode connected, rotates your egress identity when you hit the free limit, and resumes your sessions automatically."
      />

      <Card className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 grid-fade opacity-30" />
        <div className="pointer-events-none absolute -right-20 -top-24 size-64 rounded-full bg-indigo-500/[0.12] blur-3xl" />
        <div className="relative flex flex-col gap-5 p-6 sm:flex-row sm:items-center">
          <BrandMark size={64} glow />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-[20px] font-semibold tracking-[-0.02em] text-zinc-50">
                VoidPT
              </h2>
              <Badge variant="secondary" className="font-mono">
                v{meta.version}
              </Badge>
              <Badge variant="brand" dot>
                MIT
              </Badge>
            </div>
            <p className="mt-1 text-[12px] text-zinc-500">{meta.tagline}</p>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[10.5px] text-zinc-600">
              <span className="inline-flex items-center gap-1.5">
                <Code2 className="size-3" />
                Built by{" "}
                <button
                  type="button"
                  onClick={() => open("https://github.com/limoonsdev")}
                  className="text-zinc-300 underline decoration-zinc-700 underline-offset-2 transition-colors hover:text-white"
                >
                  limoonsdev
                </button>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="size-3 text-emerald-400/70" />
                Open source · MIT licensed
              </span>
            </div>
          </div>
          <div className="flex shrink-0 flex-col gap-2">
            <Button size="sm" onClick={() => open("https://github.com/limoonsdev")}>
              <Github />
              github.com/limoonsdev
              <ArrowUpRight />
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => open("https://opencode.ai")}
            >
              <Terminal />
              opencode.ai
            </Button>
          </div>
        </div>
      </Card>

      <div className="mt-3 grid gap-3 md:grid-cols-2">
        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
              <Heart className="size-3.5 text-red-400/80" />
              Credits
            </div>
            <p className="mt-0.5 text-[10px] text-zinc-600">
              This project builds on the excellent work of others.
            </p>
          </div>
          <div className="space-y-3 p-4">
            <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] p-3">
              <div className="text-[11.5px] font-medium text-zinc-200">Avatar · ShadowySphinX</div>
              <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">
                Original Opencode Unlimited architecture, WARP rotation logic, Zen Guard and Keeper
                workers. This build preserves that MIT-licensed foundation and redesigns the
                interface.
              </p>
              <Button
                size="xs"
                variant="link"
                className="mt-1.5 h-auto p-0"
                onClick={() => open("https://github.com/ShadowySphinX")}
              >
                github.com/ShadowySphinX
                <ArrowUpRight />
              </Button>
            </div>
            <div className="rounded-lg border border-white/[0.05] bg-white/[0.018] p-3">
              <div className="text-[11.5px] font-medium text-zinc-200">OpenCode</div>
              <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">
                The AI coding agent this app protects and automates.
              </p>
              <Button
                size="xs"
                variant="link"
                className="mt-1.5 h-auto p-0"
                onClick={() => open("https://opencode.ai")}
              >
                opencode.ai
                <ArrowUpRight />
              </Button>
            </div>
            <div className="flex items-center gap-2 text-[10px] text-zinc-700">
              <Scale className="size-3" />
              MIT License — original copyright notices are retained in the source tree.
            </div>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="border-b border-white/[0.05] px-4 py-3">
            <div className="flex items-center gap-1.5 text-[12px] font-semibold text-zinc-200">
              <Layers className="size-3.5 text-indigo-300/80" />
              Built with
            </div>
            <p className="mt-0.5 text-[10px] text-zinc-600">
              A modern desktop web stack shipped as a single executable.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-1.5 p-4">
            {STACK.map((item) => (
              <div
                key={item.name}
                className="rounded-lg border border-white/[0.05] bg-white/[0.018] px-2.5 py-2"
              >
                <div className="truncate text-[10.5px] font-medium text-zinc-300">{item.name}</div>
                <div className="truncate text-[9px] text-zinc-700">{item.detail}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="mt-3 grid gap-3 md:grid-cols-3">
        <Card className="p-4">
          <Boxes className="size-4 text-zinc-500" />
          <div className="mt-2 text-[11.5px] font-medium text-zinc-200">What it does</div>
          <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">
            Keeps a local proxy lane open, watches OpenCode for free-limit errors, and rotates a
            fresh Cloudflare /64 when needed.
          </p>
        </Card>
        <Card className="p-4">
          <Sparkles className="size-4 text-zinc-500" />
          <div className="mt-2 text-[11.5px] font-medium text-zinc-200">How it stays safe</div>
          <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">
            All traffic stays on your machine. The app only rotates network identity; it never touches
            your projects or sends data anywhere.
          </p>
        </Card>
        <Card className="p-4">
          <Coffee className="size-4 text-zinc-500" />
          <div className="mt-2 text-[11.5px] font-medium text-zinc-200">Support the work</div>
          <p className="mt-1 text-[10.5px] leading-relaxed text-zinc-600">
            Star the repos, report issues, or send a note. Free software runs on gratitude.
          </p>
        </Card>
      </div>

      <Separator className="my-6" />

      <div className="flex flex-col items-center gap-1.5 pb-4 text-center">
        <div className="font-mono text-[9.5px] uppercase tracking-[0.16em] text-zinc-700">
          VoidPT
        </div>
        <div className="text-[10px] text-zinc-600">
          {bootstrap?.install_dir ? (
            <span className="font-mono">{bootstrap.install_dir}</span>
          ) : (
            "Made for Windows 11"
          )}
        </div>
        <div className="text-[9.5px] text-zinc-800">
          © {new Date().getFullYear()} limoonsdev · MIT License · Not affiliated with OpenCode
        </div>
      </div>
    </div>
  );
}
