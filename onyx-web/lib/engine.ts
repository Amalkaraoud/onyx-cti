"use client";

import { useEffect, useState } from "react";
import { asset } from "./config";

export type EngineStatus =
  | { state: "idle" }
  | { state: "loading" }
  | { state: "ready"; version: string; digest: string; ms: number }
  | { state: "error"; error: string };

export type EngineResponse<T> = { ok: true; result: T } | { ok: false; error: string };

type Pending = (r: EngineResponse<unknown>) => void;

let worker: Worker | null = null;
let status: EngineStatus = { state: "idle" };
let nextId = 1;
const pending = new Map<number, Pending>();
const listeners = new Set<(s: EngineStatus) => void>();

function setStatus(s: EngineStatus) {
  status = s;
  listeners.forEach((l) => l(s));
}

function ensureWorker(): Worker {
  if (worker) return worker;
  setStatus({ state: "loading" });
  worker = new Worker(asset("engine-worker.js"), { type: "module" });
  worker.onmessage = (e: MessageEvent) => {
    const msg = e.data as { type: string; id?: number; response?: EngineResponse<unknown>; version?: string; digest?: string; ms?: number };
    if (msg.type === "ready") {
      setStatus({ state: "ready", version: msg.version ?? "?", digest: msg.digest ?? "", ms: msg.ms ?? 0 });
    } else if (msg.type === "result" && msg.id !== undefined) {
      const resolve = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.response && !msg.response.ok && status.state === "loading") {
        setStatus({ state: "error", error: msg.response.error });
      }
      resolve?.(msg.response ?? { ok: false, error: "empty response" });
    }
  };
  worker.onerror = (e) => {
    setStatus({ state: "error", error: e.message || "the engine worker failed to start" });
    pending.forEach((p) => p({ ok: false, error: "engine unavailable" }));
    pending.clear();
    worker = null;
  };
  return worker;
}

/** Ask the in-browser Python engine. Starts Pyodide on first use (a few MB, cached afterwards). */
export function runEngine<T>(request: Record<string, unknown>): Promise<EngineResponse<T>> {
  const w = ensureWorker();
  const id = nextId++;
  return new Promise((resolve) => {
    pending.set(id, resolve as Pending);
    w.postMessage({ id, request });
  });
}

export function useEngineStatus(): EngineStatus {
  const [s, setS] = useState<EngineStatus>(status);
  useEffect(() => {
    listeners.add(setS);
    return () => {
      listeners.delete(setS);
    };
  }, []);
  return s;
}
