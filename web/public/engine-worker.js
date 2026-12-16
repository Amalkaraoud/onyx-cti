// Runs the ONYX Python scoring engines (onyx_engine) in the browser with Pyodide.
// Same code as the API and the test suite; nothing here re-implements a formula.
import { loadPyodide } from "./pyodide/pyodide.mjs";

const here = new URL("./", self.location.href);
let ready = null;

async function init() {
  const started = performance.now();
  const pyodide = await loadPyodide({ indexURL: new URL("pyodide/", here).href });
  const manifest = await (await fetch(new URL("engines/manifest.json", here))).json();
  for (const file of manifest.files) {
    if (!/^onyx_(engine|nlp)\/[a-z_]+\.py$/.test(file.path)) throw new Error(`unexpected engine path ${file.path}`);
    const body = await (await fetch(new URL(`engines/${file.path}`, here))).text();
    const target = `/home/pyodide/${file.path}`;
    pyodide.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
    pyodide.FS.writeFile(target, body);
  }
  pyodide.runPython("import sys\nsys.path.insert(0, '/home/pyodide')\nfrom onyx_engine.bridge import handle\nfrom onyx_nlp.report import handle_with_reports");
  const engine = pyodide.globals.get("handle");
  const handle = pyodide.globals.get("handle_with_reports")(engine);
  const version = JSON.parse(handle(JSON.stringify({ op: "version" }))).result.algorithm_version;
  self.postMessage({ type: "ready", digest: manifest.digest, version, ms: Math.round(performance.now() - started) });
  return handle;
}

self.onmessage = async (event) => {
  const { id, request } = event.data ?? {};
  try {
    ready = ready ?? init();
    const handle = await ready;
    self.postMessage({ type: "result", id, response: JSON.parse(handle(JSON.stringify(request))) });
  } catch (err) {
    ready = null;
    self.postMessage({ type: "result", id, response: { ok: false, error: String(err && err.message ? err.message : err) } });
  }
};
