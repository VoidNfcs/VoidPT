"use client";

import { create } from "zustand";
import { toast } from "sonner";

import { callApi } from "./bridge";
import type {
  ActionResult,
  AppMeta,
  AppState,
  BootstrapState,
} from "./types";

export type PageKey =
  | "overview"
  | "routing"
  | "protection"
  | "diagnostics"
  | "logs"
  | "setup"
  | "about";

export const FALLBACK_META: AppMeta = {
  name: "VoidPT",
  version: "4.0.0",
  author: "limoonsdev",
  author_url: "https://github.com/limoonsdev",
  credits: "Based on Opencode Unlimited by Avatar (ShadowySphinX)",
  credits_url: "https://github.com/ShadowySphinX",
  license: "MIT",
  tagline: "Unlimited sessions. Zero friction.",
};

interface RunOptions {
  loading?: string;
  success?: string;
}

interface AppStore {
  state: AppState | null;
  bootstrap: BootstrapState | null;
  meta: AppMeta;
  page: PageKey;
  hydrated: boolean;
  refreshing: boolean;
  pending: Record<string, boolean>;
  lastUpdated: number | null;
  error: string | null;
  setPage: (page: PageKey) => void;
  initialize: () => Promise<void>;
  refresh: (forceEgress?: boolean, silent?: boolean) => Promise<void>;
  refreshBootstrap: () => Promise<BootstrapState | null>;
  run: (
    key: string,
    fn: () => Promise<ActionResult>,
    options?: RunOptions,
  ) => Promise<ActionResult | null>;
  isPending: (key: string) => boolean;
}

let pollTimer: ReturnType<typeof setInterval> | null = null;

export const useAppStore = create<AppStore>((set, get) => ({
  state: null,
  bootstrap: null,
  meta: FALLBACK_META,
  page: "overview",
  hydrated: false,
  refreshing: false,
  pending: {},
  lastUpdated: null,
  error: null,

  setPage: (page) => set({ page }),

  initialize: async () => {
    const tasks = [
      get().refresh(false, true),
      get().refreshBootstrap(),
      callApi<AppMeta>("get_app_meta")
        .then((meta) => {
          if (meta && meta.name) set({ meta });
        })
        .catch(() => undefined),
    ];
    await Promise.all(tasks);
    set({ hydrated: true });
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => {
      if (typeof document !== "undefined" && document.hidden) return;
      void get().refresh(false, true);
    }, 5000);
  },

  refresh: async (forceEgress = false, silent = false) => {
    if (get().refreshing) return;
    set({ refreshing: true });
    try {
      const state = await callApi<AppState>("get_state", forceEgress);
      if (state && state.warp) {
        set({ state, lastUpdated: Date.now(), error: null });
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      set({ error: message });
      if (!silent) toast.error(message);
    } finally {
      set({ refreshing: false });
    }
  },

  refreshBootstrap: async () => {
    try {
      const bootstrap = await callApi<BootstrapState>("get_bootstrap_state");
      if (bootstrap) set({ bootstrap });
      return bootstrap ?? null;
    } catch {
      return null;
    }
  },

  run: async (key, fn, options) => {
    if (get().pending[key]) return null;
    set((s) => ({ pending: { ...s.pending, [key]: true } }));
    const toastId = options?.loading ? toast.loading(options.loading) : undefined;
    try {
      const result = await fn();
      if (toastId !== undefined) toast.dismiss(toastId);
      if (result?.ok === false) {
        toast.error(result.message || "Something went wrong.");
      } else {
        toast.success(result?.message || options?.success || "Done.");
      }
      await get().refresh(false, true);
      return result;
    } catch (error) {
      if (toastId !== undefined) toast.dismiss(toastId);
      const message = error instanceof Error ? error.message : String(error);
      toast.error(message);
      return null;
    } finally {
      set((s) => {
        const pending = { ...s.pending };
        delete pending[key];
        return { pending };
      });
    }
  },

  isPending: (key) => Boolean(get().pending[key]),
}));

export function usePending(key: string) {
  return useAppStore((s) => Boolean(s.pending[key]));
}
