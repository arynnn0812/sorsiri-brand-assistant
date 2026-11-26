import type { Metadata, Viewport } from "next";
import { GeistMono } from "geist/font/mono";
import { GeistSans } from "geist/font/sans";

import "@copilotkit/react-core/v2/styles.css";
import "./globals.css";

// Self-hosted via the `geist` package, so builds don't depend on reaching Google Fonts.
export const metadata: Metadata = {
  title: "Brand Intelligence Assistant · Sorsiri assessment",
  description: "Capture founder context into a structured Brand Brief and write culture-aware copy, with live shared state between the AI agent and the UI.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
