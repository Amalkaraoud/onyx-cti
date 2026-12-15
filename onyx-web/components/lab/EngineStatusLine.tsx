"use client";

import { useEngineStatus } from "@/lib/engine";

export function EngineStatusLine() {
  const s = useEngineStatus();
  return (
    <p className="small" role="status" aria-live="polite">
      {s.state === "idle" && "The Python engine starts on first use (about 4 MB compressed, then cached by your browser)."}
      {s.state === "loading" && "Starting the Python engine in your browser…"}
      {s.state === "ready" && <>Python engine ready: onyx_core intel {s.version}, source digest <span className="mono">{s.digest.slice(0, 12)}</span>, started in {(s.ms / 1000).toFixed(1)} s.</>}
      {s.state === "error" && <>The Python engine could not start: {s.error}. The precomputed results below are still valid.</>}
    </p>
  );
}
