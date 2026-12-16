import type { ReactNode } from "react";

export function Loading({ what = "data" }: { what?: string }) {
  return <p role="status" aria-live="polite">Loading {what}…</p>;
}

export function ErrorState({ error }: { error: string }) {
  return (
    <div className="notice" role="alert">
      <strong>This view could not load its data.</strong>
      <p className="small" style={{ margin: "0.3rem 0 0" }}>{error}</p>
    </div>
  );
}

export function Unavailable({ children }: { children: ReactNode }) {
  return (
    <div className="notice" role="note">
      <strong>Source unavailable in this build. </strong>
      {children}
    </div>
  );
}

export function SyntheticNotice({ children }: { children: ReactNode }) {
  return (
    <p className="notice synthetic" role="note">
      <strong>Synthetic scenario. </strong>
      {children}
    </p>
  );
}
