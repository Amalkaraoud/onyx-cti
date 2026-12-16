import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { API_URL } from "@/lib/config";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "ONYX CTI: explainable threat intelligence", template: "%s · ONYX CTI" },
  description:
    "ONYX CTI: open threat data with provenance, scores you can audit, a lab that shows why two indicators with the same score end up far apart, and an analyst workspace backed by a REST API.",
  robots: { index: true, follow: true },
  referrer: "no-referrer",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#ffffff" };

// The workspace calls the API, so its origin (and only it) is added to connect-src.
const API_ORIGIN = (() => {
  try { return API_URL ? new URL(API_URL).origin : ""; } catch { return ""; }
})();

// Static hosts (GitHub Pages, and Render without its header rules) may not send HTTP security headers, so the policy is set here.
// 'wasm-unsafe-eval' lets the self-hosted Python runtime compile WebAssembly;
// 'unsafe-inline' for scripts is required by the statically exported Next.js runtime.
const CSP = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'",
  "worker-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  `connect-src 'self'${API_ORIGIN ? " " + API_ORIGIN : ""}`,
  "font-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'none'",
].join("; ");

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <meta httpEquiv="Content-Security-Policy" content={CSP} />
      </head>
      <body>
        <a href="#main" className="skip-link">Skip to content</a>
        <SiteHeader />
        <div className="edition-bar" role="note">
          <div className="container">
            <strong>Public demonstration.</strong>
            <span>Real open-source data with its provenance; lab scenarios and workspace indicators are synthetic and labelled. No tracking.</span>
          </div>
        </div>
        <main id="main" tabIndex={-1}>
          <div className="container">{children}</div>
        </main>
        <SiteFooter />
      </body>
    </html>
  );
}
