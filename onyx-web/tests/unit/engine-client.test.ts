import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

// A stand-in Worker: records messages and lets the test answer them.
class FakeWorker {
  static last: FakeWorker | null = null;
  onmessage: ((e: MessageEvent) => void) | null = null;
  onerror: ((e: ErrorEvent) => void) | null = null;
  sent: { id: number; request: unknown }[] = [];
  constructor(public url: string, public opts: object) { FakeWorker.last = this; }
  postMessage(m: { id: number; request: unknown }) { this.sent.push(m); }
  emit(data: unknown) { this.onmessage?.({ data } as MessageEvent); }
}

describe("engine client", () => {
  it("starts one worker, tracks its status and routes answers by id", async () => {
    vi.stubGlobal("Worker", FakeWorker);
    vi.resetModules();
    const engine = await import("@/lib/engine");
    const { result } = renderHook(() => engine.useEngineStatus());
    expect(result.current.state).toBe("idle");

    let p1!: Promise<unknown>;
    let p2!: Promise<unknown>;
    act(() => {
      p1 = engine.runEngine<{ v: number }>({ op: "version" });
      p2 = engine.runEngine<{ v: number }>({ op: "score" });
    });
    const w = FakeWorker.last!;
    expect(w.url).toMatch(/engine-worker\.js$/);
    expect(w.sent.map((m) => m.id)).toEqual([1, 2]);
    expect(result.current.state).toBe("loading");

    act(() => w.emit({ type: "ready", version: "2.0.0", digest: "abc", ms: 900 }));
    expect(result.current).toEqual({ state: "ready", version: "2.0.0", digest: "abc", ms: 900 });
    act(() => {
      w.emit({ type: "result", id: 2, response: { ok: false, error: "bad" } });
      w.emit({ type: "result", id: 1, response: { ok: true, result: { v: 1 } } });
    });
    await expect(p1).resolves.toEqual({ ok: true, result: { v: 1 } });
    await expect(p2).resolves.toEqual({ ok: false, error: "bad" });
    void engine.runEngine({ op: "x" });
    expect(FakeWorker.last).toBe(w); // reused
  });

  it("reports a failed start and fails pending calls", async () => {
    vi.stubGlobal("Worker", FakeWorker);
    vi.resetModules();
    const engine = await import("@/lib/engine");
    const { result } = renderHook(() => engine.useEngineStatus());
    let p!: Promise<unknown>;
    act(() => { p = engine.runEngine({ op: "version" }); });
    const w = FakeWorker.last!;
    act(() => w.emit({ type: "result", id: 1, response: { ok: false, error: "no pyodide" } }));
    expect(result.current).toEqual({ state: "error", error: "no pyodide" });
    await expect(p).resolves.toEqual({ ok: false, error: "no pyodide" });
    const p2 = engine.runEngine({ op: "version" });
    act(() => w.onerror?.({ message: "" } as ErrorEvent));
    await expect(p2).resolves.toEqual({ ok: false, error: "engine unavailable" });
    expect(result.current).toEqual({ state: "error", error: "the engine worker failed to start" });
  });
});
