import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";

const script = join(__dirname, "..", "..", "scripts", "third-party-notices.mjs");
const tmp = mkdtempSync(join(tmpdir(), "onyx-licences-"));
afterAll(() => rmSync(tmp, { recursive: true, force: true }));

function lockWith(packages: Record<string, object>): string {
  const path = join(tmp, `lock-${Object.keys(packages).length}-${Math.round(performance.now())}.json`);
  writeFileSync(path, JSON.stringify({ lockfileVersion: 3, packages: { "": {}, ...packages } }));
  return path;
}

describe("third-party licence gate", () => {
  it("accepts the real lockfile and writes notices for Pyodide and the shipped runtime", () => {
    const out = join(tmp, "notices.txt");
    execFileSync(process.execPath, [script, "--check", "--out", out], { stdio: "pipe" });
    const text = readFileSync(out, "utf8");
    expect(text).toContain("Mozilla Public License 2.0");
    expect(text).toMatch(/^react \d/m);
    expect(text).toMatch(/^next \d/m);
    expect(text).not.toMatch(/^@img\/sharp/m);
    expect(text).not.toMatch(/^vitest /m);
  });

  it("refuses a shipped package under a licence outside the allow-list", () => {
    const lock = lockWith({ "node_modules/copyleft-lib": { version: "1.0.0", license: "GPL-3.0-only" } });
    const run = spawnSync(process.execPath, [script, "--check", "--lock", lock], { encoding: "utf8" });
    expect(run.status).toBe(1);
    expect(run.stderr).toContain("copyleft-lib@1.0.0 is licensed GPL-3.0-only");
  });

  it("ignores development and optional packages, and reads OR / AND expressions", () => {
    const lock = lockWith({
      "node_modules/test-tool": { version: "1.0.0", license: "GPL-3.0-only", dev: true },
      "node_modules/platform-binary": { version: "1.0.0", license: "LGPL-3.0-or-later", optional: true },
      "node_modules/dual": { version: "1.0.0", license: "(MIT OR GPL-3.0-only)" },
      "node_modules/both": { version: "1.0.0", license: "MIT AND LGPL-3.0-only" },
    });
    const run = spawnSync(process.execPath, [script, "--check", "--lock", lock], { encoding: "utf8" });
    expect(run.status).toBe(1);
    expect(run.stderr).toContain("both@1.0.0");
    expect(run.stderr).not.toContain("dual@");
    expect(run.stderr).not.toContain("test-tool");
    expect(run.stderr).not.toContain("platform-binary");
  });
});
