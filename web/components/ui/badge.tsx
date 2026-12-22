import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[10.5px] font-medium leading-4 transition-colors",
  {
    variants: {
      variant: {
        default: "border-white/[0.08] bg-white/[0.055] text-zinc-300",
        secondary: "border-transparent bg-white/[0.04] text-zinc-400",
        outline: "border-white/[0.12] text-zinc-400",
        success: "border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300",
        warning: "border-amber-400/20 bg-amber-400/[0.08] text-amber-300",
        danger: "border-red-400/20 bg-red-400/[0.08] text-red-300",
        info: "border-sky-400/20 bg-sky-400/[0.08] text-sky-300",
        brand: "border-indigo-400/25 bg-indigo-400/[0.1] text-indigo-300",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {
  dot?: boolean;
}

function Badge({ className, variant, dot, children, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props}>
      {dot ? (
        <span
          className={cn(
            "size-1.5 rounded-full",
            variant === "success" && "bg-emerald-400",
            variant === "warning" && "bg-amber-400",
            variant === "danger" && "bg-red-400",
            variant === "info" && "bg-sky-400",
            variant === "brand" && "bg-indigo-400",
            (!variant || variant === "default" || variant === "secondary" || variant === "outline") &&
              "bg-zinc-500",
          )}
        />
      ) : null}
      {children}
    </div>
  );
}

export { Badge, badgeVariants };
