import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-[13px] font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400/60 disabled:pointer-events-none disabled:opacity-45 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 active:translate-y-px",
  {
    variants: {
      variant: {
        default:
          "bg-white text-zinc-950 shadow-[0_1px_0_0_rgba(255,255,255,0.35)_inset,0_8px_24px_-12px_rgba(255,255,255,0.35)] hover:bg-zinc-200",
        secondary:
          "border border-white/[0.08] bg-white/[0.055] text-zinc-100 shadow-sm hover:border-white/[0.14] hover:bg-white/[0.09]",
        outline:
          "border border-white/[0.1] bg-transparent text-zinc-200 hover:border-white/[0.18] hover:bg-white/[0.05]",
        ghost: "text-zinc-400 hover:bg-white/[0.06] hover:text-zinc-100",
        destructive:
          "border border-red-500/25 bg-red-500/10 text-red-300 hover:border-red-500/40 hover:bg-red-500/15",
        dangerSolid:
          "bg-red-500 text-white shadow-[0_8px_24px_-12px_rgba(239,68,68,0.8)] hover:bg-red-400",
        success:
          "border border-emerald-400/25 bg-emerald-400/10 text-emerald-300 hover:border-emerald-400/40 hover:bg-emerald-400/15",
        link: "text-indigo-300 underline-offset-4 hover:underline",
      },
      size: {
        default: "h-9 px-4",
        sm: "h-8 gap-1.5 rounded-md px-3 text-xs",
        xs: "h-7 rounded-md px-2 text-[11px]",
        lg: "h-11 rounded-xl px-6 text-sm",
        icon: "size-8",
        iconSm: "size-7 rounded-md",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
  loading?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    { className, variant, size, asChild = false, loading = false, children, disabled, ...props },
    ref,
  ) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        disabled={disabled || loading}
        {...props}
      >
        {loading ? (
          <>
            <Loader2 className="animate-spin" />
            {children}
          </>
        ) : (
          children
        )}
      </Comp>
    );
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
