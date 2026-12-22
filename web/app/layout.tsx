import type { Metadata, Viewport } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";

import { Providers } from "@/components/providers";

import "./globals.css";

export const metadata: Metadata = {
  title: "VoidPT",
  description:
    "Unlimited OpenCode sessions. A Windows control center by limoonsdev with automatic identity rotation and session resume.",
  applicationName: "VoidPT",
  authors: [{ name: "limoonsdev", url: "https://github.com/limoonsdev" }],
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  themeColor: "#050506",
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  userScalable: false,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="overflow-hidden">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
