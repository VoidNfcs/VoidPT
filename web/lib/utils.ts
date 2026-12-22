import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatRelative(epochSeconds?: number | null): string {
  if (!epochSeconds) return "never";
  const delta = Math.max(0, Math.floor(Date.now() / 1000 - epochSeconds));
  if (delta < 5) return "just now";
  if (delta < 60) return `${delta}s ago`;
  if (delta < 3600) return `${Math.floor(delta / 60)}m ago`;
  if (delta < 86400) return `${Math.floor(delta / 3600)}h ago`;
  return `${Math.floor(delta / 86400)}d ago`;
}

export function formatClock(epochSeconds?: number | null): string {
  if (!epochSeconds) return "never";
  return new Date(epochSeconds * 1000).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function shortAddress(value?: string | null, length = 20): string {
  if (!value) return "—";
  if (value.length <= length) return value;
  return `${value.slice(0, Math.max(8, length - 9))}…${value.slice(-8)}`;
}

export function formatBytes(bytes?: number | null): string {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(units.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)));
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

export function heartbeatLabel(seconds?: number | null): {
  label: string;
  healthy: boolean;
} {
  if (seconds === null || seconds === undefined) return { label: "no signal", healthy: false };
  if (seconds < 60) return { label: `${Math.max(1, Math.round(seconds))}s ago`, healthy: true };
  if (seconds < 240) return { label: `${Math.round(seconds / 60)}m ago`, healthy: true };
  return { label: `${Math.round(seconds / 60)}m ago`, healthy: false };
}

export function plural(count: number, singular: string, pluralForm?: string) {
  return `${count} ${count === 1 ? singular : pluralForm ?? `${singular}s`}`;
}
