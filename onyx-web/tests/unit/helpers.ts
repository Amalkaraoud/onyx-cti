// Shared test helpers: the real datasets the pipeline wrote, and the real Python
// engines under Pyodide, so component tests exercise the same code as the site.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { loadPyodide } from "pyodide";
import type { DatasetName } from "@/lib/schemas";
import { DATASETS } from "@/lib/schemas";

const pub = join(__dirname, "..", "..", "public");

export function fixture(name: DatasetName): unknown {
  return JSON.parse(readFileSync(join(pub, "data", DATASETS[name].file), "utf8")) as unknown;
}

let bridge: Promise<(req: string) => string> | null = null;

export function pythonBridge(): Promise<(req: string) => string> {
  bridge ??= (async () => {
    const py = await loadPyodide();
    const manifest = JSON.parse(readFileSync(join(pub, "engines", "manifest.json"), "utf8")) as { files: { path: string }[] };
    for (const f of manifest.files) {
      const target = `/home/pyodide/${f.path}`;
      py.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
      py.FS.writeFile(target, readFileSync(join(pub, "engines", f.path), "utf8"));
    }
    py.runPython("import sys\nsys.path.insert(0, '/home/pyodide')\nfrom onyx_core.intel.bridge import handle");
    return py.globals.get("handle") as (req: string) => string;
  })();
  return bridge;
}
