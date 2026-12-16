"use client";

import { Finder } from "./Finder";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/dashboard/", label: "Overview" },
  { href: "/lab/", label: "Signal Lab" },
  { href: "/analyzer/", label: "Analyzer" },
  { href: "/indicators/", label: "Indicators" },
  { href: "/vulnerabilities/", label: "Vulnerabilities" },
  { href: "/actors/", label: "Groups" },
  { href: "/attack/", label: "ATT&CK" },
  { href: "/workspace/", label: "Workspace" },
  { href: "/methodology/", label: "Methodology" },
];

export function Logo() {
  return (
    <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <circle cx="16" cy="16" r="13" fill="none" stroke="#54ebdf" strokeWidth="3" />
      <circle cx="16" cy="16" r="5" fill="#54ebdf" />
      <path d="M16 3v6M16 23v6M3 16h6M23 16h6" stroke="#54ebdf" strokeWidth="2" />
    </svg>
  );
}

export function SiteHeader() {
  const path = usePathname() ?? "/";
  return (
    <header className="site-header">
      <div className="container">
        <Link href="/" className="brand"><Logo />ONYX CTI</Link>
        <nav aria-label="Main">
          <ul className="nav">
            {NAV.map((n) => (
              <li key={n.href}>
                <Link href={n.href} aria-current={path.startsWith(n.href.replace(/\/$/, "")) ? "page" : undefined}>{n.label}</Link>
              </li>
            ))}
          </ul>
        </nav>
        <Finder />
      </div>
    </header>
  );
}
