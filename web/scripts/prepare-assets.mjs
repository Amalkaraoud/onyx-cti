// Copies the Pyodide runtime and the real Python scoring engines into public/
// so the static site can run them in the browser, and checks the dataset.
// Only the dependency-free scoring package (engine/onyx_engine) is shipped.
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { collect, render } from "./third-party-notices.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pub = join(root, "public");
const engineSrc = join(root, "..", "engine", "onyx_engine");

// 1. Pyodide runtime (self-hosted: no third-party CDN at run time).
const pyodideSrc = join(root, "node_modules", "pyodide");
const pyodideDst = join(pub, "pyodide");
rmSync(pyodideDst, { recursive: true, force: true });
mkdirSync(pyodideDst, { recursive: true });
for (const f of ["pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json", "package.json"]) {
  cpSync(join(pyodideSrc, f), join(pyodideDst, f));
}

// 1b. Licence gate and notices for the third-party code that the site ships.
const notices = collect(join(root, "package-lock.json"));
if (notices.refused.length) {
  for (const r of notices.refused) console.error(`refused: ${r.name}@${r.version} is licensed ${r.licence}`);
  process.exit(1);
}
writeFileSync(join(pub, "THIRD-PARTY-NOTICES.txt"), render(notices.shipped));

// 2. Engine sources: the modules of engine/onyx_engine, standard library only.
const engineFiles = readdirSync(engineSrc).filter((f) => f.endsWith(".py"));
const enginesDst = join(pub, "engines");
rmSync(enginesDst, { recursive: true, force: true });
const files = [];
const ship = (rel, body) => {
  const dst = join(enginesDst, "onyx_engine", rel);
  mkdirSync(dirname(dst), { recursive: true });
  writeFileSync(dst, body);
  files.push({ path: `onyx_engine/${rel}`, sha256: createHash("sha256").update(body).digest("hex"), bytes: body.length });
};
for (const rel of engineFiles.sort()) ship(rel, readFileSync(join(engineSrc, rel)));

// 2b. Report preparation (rules only, standard library) and the ONNX Runtime files.
const nlpSrc = join(root, "..", "nlp", "onyx_nlp");
for (const rel of ["__init__.py", "iocs.py", "report.py", "text.py"]) {
  const body = readFileSync(join(nlpSrc, rel));
  const dst = join(enginesDst, "onyx_nlp", rel);
  mkdirSync(dirname(dst), { recursive: true });
  writeFileSync(dst, body);
  files.push({ path: `onyx_nlp/${rel}`, sha256: createHash("sha256").update(body).digest("hex"), bytes: body.length });
}
const digest = createHash("sha256").update(files.map((f) => f.sha256).join("")).digest("hex");
writeFileSync(join(enginesDst, "manifest.json"), JSON.stringify({ digest, files }, null, 2));
const ortDst = join(pub, "ort");
rmSync(ortDst, { recursive: true, force: true });
mkdirSync(ortDst, { recursive: true });
for (const f of ["ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"]) {
  cpSync(join(root, "node_modules", "onnxruntime-web", "dist", f), join(ortDst, f));
}
// The model is only there if it was built (nlp/tools/build_model.py); the page says so otherwise.
const modelSrc = join(root, "..", "nlp", "model");
const modelDst = join(pub, "model");
rmSync(modelDst, { recursive: true, force: true });
const hasModel = existsSync(join(modelSrc, "model_quantized.onnx"));
mkdirSync(modelDst, { recursive: true });
writeFileSync(join(modelDst, "status.json"), JSON.stringify({ available: hasModel }));
if (hasModel) {
  for (const f of ["model_quantized.onnx", "vocab.txt"]) cpSync(join(modelSrc, f), join(modelDst, f));
  cpSync(join(nlpSrc, "techniques.json"), join(modelDst, "techniques.json"));
}

// 3. Dataset built by onyx-pipeline.
const dataManifest = join(pub, "data", "manifest.json");
if (!existsSync(dataManifest)) {
  const msg =
    "public/data/manifest.json is missing. Build the dataset first:\n" +
    "  python -m onyx_pipeline build --out web/public/data";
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
