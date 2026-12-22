"use client";

import { Toaster as Sonner } from "sonner";

export function Toaster() {
  return (
    <Sonner
      theme="dark"
      position="bottom-right"
      gap={8}
      toastOptions={{
        classNames: {
          toast:
            "!rounded-xl !border !border-white/[0.09] !bg-[#0d0d10] !text-zinc-200 !shadow-2xl !shadow-black/60 !text-[12.5px]",
          title: "!text-zinc-100 !text-[12.5px] !font-medium",
          description: "!text-zinc-500 !text-[11.5px]",
          icon: "!text-indigo-300",
          success: "[&_[data-icon]]:!text-emerald-400",
          error: "[&_[data-icon]]:!text-red-400",
          actionButton: "!bg-white !text-black !text-xs",
          cancelButton: "!bg-white/[0.06] !text-zinc-300 !text-xs",
        },
      }}
    />
  );
}
