import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "AI model tracker",
  description: "Top-tier AI models by use domain, with uncertainty, cost and history.",
};

export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
