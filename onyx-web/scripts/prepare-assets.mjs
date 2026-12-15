// Copies the Pyodide runtime and the real Python scoring engines into public/
// so the static site can run them in the browser, and checks the dataset.
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pub = join(root, "public");
const core = join(root, "..", "onyx-core", "onyx_core");

// 1. Pyodide runtime (self-hosted: no third-party CDN at run time).
const pyodideSrc = join(root, "node_modules", "pyodide");
const pyodideDst = join(pub, "pyodide");
rmSync(pyodideDst, { recursive: true, force: true });
mkdirSync(pyodideDst, { recursive: true });
for (const f of ["pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json", "package.json"]) {
  cpSync(join(pyodideSrc, f), join(pyodideDst, f));
}

// 2. Engine sources: only the dependency-free modules the bridge needs.
const engineFiles = [
  "__init__.py",
  "services/__init__.py",
  "services/decay_engine.py",
  "services/confidence_composite.py",
  ...readdirSync(join(core, "intel")).filter((f) => f.endsWith(".py")).map((f) => `intel/${f}`),
];
const enginesDst = join(pub, "engines");
rmSync(enginesDst, { recursive: true, force: true });
const files = [];
for (const rel of engineFiles.sort()) {
  const src = join(core, rel);
  const dst = join(enginesDst, "onyx_core", rel);
  mkdirSync(dirname(dst), { recursive: true });
  cpSync(src, dst);
  const body = readFileSync(src);
  files.push({ path: `onyx_core/${rel}`, sha256: createHash("sha256").update(body).digest("hex"), bytes: body.length });
}
const digest = createHash("sha256").update(files.map((f) => f.sha256).join("")).digest("hex");
writeFileSync(join(enginesDst, "manifest.json"), JSON.stringify({ digest, files }, null, 2));

// 3. Dataset built by onyx-pipeline.
const dataManifest = join(pub, "data", "manifest.json");
if (!existsSync(dataManifest)) {
  const msg =
    "public/data/manifest.json is missing. Build the dataset first:\n" +
    "  python -m onyx_pipeline build --out onyx-web/public/data";
  if (process.env.ONYX_REQUIRE_DATA === "1") {
    console.error(msg);
    process.exit(1);
  }
  console.warn(`warning: ${msg}`);
}

const size = (dir) => readdirSync(dir).reduce((n, f) => {
  const p = join(dir, f);
  return n + (statSync(p).isDirectory() ? size(p) : statSync(p).size);
}, 0);
console.warn(
  `prepared ${relative(root, pyodideDst)} (${(size(pyodideDst) / 1e6).toFixed(1)} MB) and ` +
  `${files.length} engine files (digest ${digest.slice(0, 12)})`,
);
