// Proves that the browser edition runs the same Python scoring model as the dataset builder:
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
  py.runPython("import sys\nsys.path.insert(0, '/home/pyodide')\nfrom onyx_engine.bridge import handle");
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
      "from dataclasses import asdict\n" +
      "from onyx_engine import model, scoring\n" +
      "json.dumps({'w': asdict(model.Weights()), 'prior': model.CONTEXT_PRIOR, 'pen': scoring.CONTRADICTION_MAX_PENALTY," +
      " 'hl': model.HALF_LIFE_HOURS, 'floor': model.PERSISTENT_FLOOR, 'bounds': [model.MIN_HALF_LIFE_HOURS, model.MAX_HALF_LIFE_HOURS]," +
      " 'grades': model.GRADE_RELIABILITY, 'sources': model.SOURCE_GRADES," +
      " 'thresholds': [t for _, t in model.STATE_THRESHOLDS]," +
      " 'states': [model.freshness_state(2 ** -x) for x in (0.49, 0.51, 1.49, 1.51, 3.99, 4.01)]})",
    ) as {
      w: object; prior: number; pen: number; hl: Record<string, number>; floor: number; bounds: number[];
      grades: Record<string, number>; sources: Record<string, string>; thresholds: number[]; states: string[];
    };
    expect(got.w).toEqual(M.DEFAULT_WEIGHTS);
    expect(got.prior).toBe(M.CONTEXT_PRIOR);
    expect(got.pen).toBe(M.CONTRADICTION_MAX_PENALTY);
    expect(got.hl).toEqual(M.HALF_LIFE_HOURS);
    expect(got.floor).toBe(M.PERSISTENT_FLOOR);
    expect(got.bounds).toEqual([M.HALF_LIFE_BOUNDS.min, M.HALF_LIFE_BOUNDS.max]);
    expect(got.grades).toEqual(M.GRADE_RELIABILITY);
    expect(got.sources).toEqual(M.SOURCE_GRADES);
    const page = M.FRESHNESS_THRESHOLDS.filter((t) => t.above > 0).map((t) => t.above);
    expect(got.thresholds).toHaveLength(page.length);
    got.thresholds.forEach((v, i) => expect(v).toBeCloseTo(page[i] ?? Number.NaN, 12));
    expect(got.states).toEqual(["valid", "degrading", "degrading", "stale", "stale", "obsolete"]);
  });

  it("ships only the engine and the standard-library report modules", () => {
    const manifest = JSON.parse(readFileSync(join(pub, "engines", "manifest.json"), "utf8")) as { files: { path: string }[] };
    expect(manifest.files.every((f) => /^(onyx_engine\/[a-z_]+|onyx_nlp\/(__init__|iocs|report|text))\.py$/.test(f.path))).toBe(true);
  });
});
