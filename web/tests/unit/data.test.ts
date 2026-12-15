import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { DatasetError, loadDataset } from "@/lib/data";
import { DATASETS, type DatasetName } from "@/lib/schemas";

const dataDir = join(__dirname, "..", "..", "public", "data");
const respond = (body: unknown, status = 200) =>
  (async () => new Response(JSON.stringify(body), { status })) as unknown as typeof fetch;

describe("datasets", () => {
  it("validates every file the pipeline produced", async () => {
    for (const name of Object.keys(DATASETS) as DatasetName[]) {
      const body = JSON.parse(readFileSync(join(dataDir, DATASETS[name].file), "utf8")) as unknown;
      await expect(loadDataset(name, respond(body))).resolves.toBeTruthy();
    }
  });
  it("keeps scenario data marked as synthetic, on documentation addresses only", () => {
    const sc = JSON.parse(readFileSync(join(dataDir, "scenarios.json"), "utf8")) as { synthetic: boolean; scenarios: { indicators: { label: string }[] }[] };
    expect(sc.synthetic).toBe(true);
    for (const s of sc.scenarios) for (const i of s.indicators) expect(i.label).toMatch(/^(192\.0\.2|198\.51\.100|203\.0\.113)\./);
  });
  it("reports HTTP failures", async () => {
    await expect(loadDataset("manifest", respond({}, 404))).rejects.toThrow(/HTTP 404/);
  });
  it("refuses data that does not match the schema", async () => {
    const err = await loadDataset("cves", respond({ meta: {}, vulnerabilities: "x" })).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(DatasetError);
    expect(String(err)).toMatch(/does not match the expected schema/);
  });
});
