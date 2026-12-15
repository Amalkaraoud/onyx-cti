import type { CSSProperties, ReactNode } from "react";

/**
 * Wrapper for wide tables. It can scroll sideways on small screens, so it is
 * focusable and labelled: keyboard users can then scroll it too (WCAG 2.1.1).
 */
export function ScrollRegion({ label, children, style }: { label: string; children: ReactNode; style?: CSSProperties }) {
  return (
    <div className="table-wrap" role="region" aria-label={label} tabIndex={0} style={style}>
      {children}
    </div>
  );
}
