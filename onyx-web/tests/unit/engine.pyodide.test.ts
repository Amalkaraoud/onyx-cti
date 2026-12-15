// Proves that the browser edition runs the same Python engines as the backend:
// loads Pyodide in Node, mounts the files prepare-assets copied, calls the bridge.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { loadPyodide } from "pyodide";
import { beforeAll, describe, expect, it } from "vitest";
import * as M from "@/lib/methodology";

type Bridge = (req: string) => string;
let handle: Bridge;
let pyJson: (code: string) => unknown;
const pub = join(__dirname, "..", "..", "public");

beforeAll(async () => {
  const py = await loadPyodide();
  const manifest = JSON.parse(readFileSync(join(pub, "engines", "manifest.json"), "utf8")) as {
    files: { path: string }[];
  };
  for (const f of manifest.files) {
    const target = `/home/pyodide/${f.path}`;
    py.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
    py.FS.writeFile(target, readFileSync(join(pub, "engines", f.path), "utf8"));
  }
  py.runPython("import sys\nsys.path.insert(0, '/home/pyodide')\nfrom onyx_core.intel.bridge import handle");
  handle = py.globals.get("handle") as Bridge;
  pyJson = (code: string) => JSON.parse(py.runPython(`import json\n${code}`) as string);
}, 120_000);

const call = (req: object) => JSON.parse(handle(JSON.stringify(req))) as { ok: boolean; result: Record<string, unknown>; error?: string };

describe("Python engines under Pyodide", () => {
  it("reports the algorithm version", () => {
    expect(call({ op: "version" }).result.algorithm_version).toMatch(/^\d+\.\d+\.\d+$/);
  });

  it("matches the scores the pipeline computed with CPython", () => {
    const data = JSON.parse(readFileSync(join(pub, "data", "scenarios.json"), "utf8")) as {
      scenarios: { evaluated_at: string; indicators: { type: string; observations: object[]; final: { composite: number; inputs_digest: string } }[] }[];
    };
    for (const sc of data.scenarios) {
      for (const ind of sc.indicators) {
        const r = call({ op: "score", type: ind.type, observations: ind.observations, now: sc.evaluated_at });
        expect(r.ok).toBe(true);
        expect(r.result.composite).toBe(ind.final.composite);
        expect(r.result.inputs_digest).toBe(ind.final.inputs_digest);
      }
    }
  });

  it("returns errors instead of throwing", () => {
    const r = call({ op: "score", type: "ipv4", observations: [] });
    expect(r.ok).toBe(false);
  });

  it("matches the constants the Methodology page prints", () => {
    const got = pyJson(
      "from onyx_core.services import confidence_composite as cc, decay_engine as de\n" +
      "from onyx_core.intel import scoring\n" +
      "json.dumps({'w': cc.DEFAULT_WEIGHTS, 'prior': cc._CONTEXTUAL_RELEVANCE_PRIOR, 'pen': scoring.CONTRADICTION_MAX_PENALTY," +
      " 'ip': de._IP_HALF_LIFE_HOURS, 'rel': cc.SOURCE_RELIABILITY," +
      " 'states': [de.classify_decay_state(x).value for x in (0.81, 0.8, 0.51, 0.5, 0.16, 0.15)]})",
    ) as { w: object; prior: number; pen: number; ip: Record<string, number>; rel: Record<string, number>; states: string[] };
    expect(got.w).toEqual(M.DEFAULT_WEIGHTS);
    expect(got.prior).toBe(M.CONTEXT_PRIOR);
    expect(got.pen).toBe(M.CONTRADICTION_MAX_PENALTY);
    expect(got.ip).toEqual(M.IP_HALF_LIFE_HOURS);
    for (const [k, v] of Object.entries(M.SOURCE_RELIABILITY_SAMPLE)) expect(got.rel[k]).toBe(v);
    expect(got.states).toEqual(["valid", "degrading", "degrading", "stale", "stale", "obsolete"]);
  });
});
