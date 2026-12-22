import * as React from "react";

import { cn } from "@/lib/utils";

/**
 * The VoidPT brand mark: an obsidian squircle with a glass
 * lemniscate (the "no limit" symbol) and an emerald live-status spark.
 * Drawn as vector so it stays crisp in the titlebar and large in About.
 */
export function BrandMark({
  className,
  size = 28,
  glow = false,
}: {
  className?: string;
  size?: number;
  glow?: boolean;
}) {
  const id = React.useId().replace(/[:]/g, "");
  return (
    <span
      className={cn("relative inline-flex shrink-0 items-center justify-center", className)}
      style={{ width: size, height: size }}
    >
      {glow ? (
        <span
          className="absolute inset-[2%] rounded-[24%] bg-indigo-500/30 blur-lg"
          aria-hidden
        />
      ) : null}
      <svg
        viewBox="0 0 32 32"
        width={size}
        height={size}
        fill="none"
        className="relative"
        aria-hidden
      >
        <defs>
          <linearGradient
            id={`bm-tile-${id}`}
            x1="3"
            y1="1.5"
            x2="29"
            y2="31"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#1c1c24" />
            <stop offset="0.55" stopColor="#101016" />
            <stop offset="1" stopColor="#08080b" />
          </linearGradient>
          <radialGradient
            id={`bm-ambient-${id}`}
            cx="0"
            cy="0"
            r="1"
            gradientTransform="translate(8 6) rotate(52) scale(24)"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#4f46e5" stopOpacity="0.30" />
            <stop offset="1" stopColor="#4f46e5" stopOpacity="0" />
          </radialGradient>
          <linearGradient
            id={`bm-gloss-${id}`}
            x1="16"
            y1="1"
            x2="16"
            y2="17"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#ffffff" stopOpacity="0.12" />
            <stop offset="1" stopColor="#ffffff" stopOpacity="0" />
          </linearGradient>
          <linearGradient
            id={`bm-stroke-${id}`}
            x1="7"
            y1="11"
            x2="25"
            y2="21"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#c7d2fe" />
            <stop offset="0.46" stopColor="#818cf8" />
            <stop offset="1" stopColor="#22d3ee" />
          </linearGradient>
          <filter
            id={`bm-blur-${id}`}
            x="-45%"
            y="-45%"
            width="190%"
            height="190%"
            colorInterpolationFilters="sRGB"
          >
            <feGaussianBlur stdDeviation="1.15" />
          </filter>
        </defs>

        {/* Tile, ambience, top gloss and glass rim. */}
        <rect
          x="0.6"
          y="0.6"
          width="30.8"
          height="30.8"
          rx="9.2"
          fill={`url(#bm-tile-${id})`}
        />
        <rect
          x="0.6"
          y="0.6"
          width="30.8"
          height="30.8"
          rx="9.2"
          fill={`url(#bm-ambient-${id})`}
        />
        <rect
          x="1.2"
          y="1.2"
          width="29.6"
          height="29.6"
          rx="8.6"
          fill={`url(#bm-gloss-${id})`}
        />
        <rect
          x="0.6"
          y="0.6"
          width="30.8"
          height="30.8"
          rx="9.2"
          stroke="#ffffff"
          strokeOpacity="0.10"
          strokeWidth="1.1"
        />

        {/* Soft neon halo behind the lemniscate. */}
        <path
          d="M16 16C18.2 13.8 19.6 11.9 21.8 11.9C23.3 11.9 24.2 13.5 24.2 16C24.2 18.5 23.3 20.1 21.8 20.1C19.6 20.1 18.2 18.2 16 16C13.8 18.2 12.4 20.1 10.2 20.1C8.7 20.1 7.8 18.5 7.8 16C7.8 13.5 8.7 11.9 10.2 11.9C12.4 11.9 13.8 13.8 16 16Z"
          stroke={`url(#bm-stroke-${id})`}
          strokeWidth="3.4"
          strokeOpacity="0.55"
          strokeLinecap="round"
          strokeLinejoin="round"
          filter={`url(#bm-blur-${id})`}
        />

        {/* Glass tube. */}
        <path
          d="M16 16C18.2 13.8 19.6 11.9 21.8 11.9C23.3 11.9 24.2 13.5 24.2 16C24.2 18.5 23.3 20.1 21.8 20.1C19.6 20.1 18.2 18.2 16 16C13.8 18.2 12.4 20.1 10.2 20.1C8.7 20.1 7.8 18.5 7.8 16C7.8 13.5 8.7 11.9 10.2 11.9C12.4 11.9 13.8 13.8 16 16Z"
          stroke={`url(#bm-stroke-${id})`}
          strokeWidth="2.15"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Specular running along the top of the tube. */}
        <path
          d="M10.4 12.6C12.4 12.5 13.7 13.9 15.5 15.7M20.2 12.4C21.6 12.5 22.6 13.4 23.1 14.6"
          stroke="#f2f7ff"
          strokeOpacity="0.5"
          strokeWidth="0.7"
          strokeLinecap="round"
        />

        {/* Live status spark. */}
        <circle cx="25.2" cy="7" r="2.15" fill="#062e24" fillOpacity="0.9" />
        <circle cx="25.2" cy="7" r="1.45" fill="#10b981" />
        <circle cx="24.8" cy="6.6" r="0.55" fill="#a7f3d0" />
      </svg>
    </span>
  );
}

export function BrandWordmark({
  className,
  showBadge = true,
}: {
  className?: string;
  showBadge?: boolean;
}) {
  return (
    <div className={cn("flex min-w-0 items-center gap-2", className)}>
      <span className="truncate text-[12.5px] font-semibold tracking-[-0.01em] text-zinc-100">
        OpenCode<span className="text-zinc-500">With</span>NoLimit
      </span>
      {showBadge ? (
        <span className="rounded border border-white/[0.09] bg-white/[0.035] px-1.5 py-[1px] font-mono text-[9px] font-medium text-zinc-500">
          v4.0
        </span>
      ) : null}
    </div>
  );
}
