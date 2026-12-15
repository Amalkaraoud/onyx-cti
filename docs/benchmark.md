# Benchmark

Measured on **2026-12-15** in a Linux container with 4 vCPUs and 15 GB of RAM, Python 3.13, Node.js 22, Chromium from the Playwright 1.57.0 image. These numbers describe this environment only. A visitor's laptop or phone will differ, and network download time is not included unless stated.

## Engine (Python, native)

Median of repeated calls through `onyx_core.intel.bridge.handle`. The `score` row was re-measured with algorithm 3.0.0; the other rows date from the 2.0.0 build of the same day, whose code paths for timelines and group comparison did not change in structure.

| Operation | Input | Median time |
|---|---|---|
| `score` | one indicator, 5 observations (algorithm 3.0.0) | 0.152 ms |
| `timeline` | one indicator, default step | 2.31 ms |
| `compare` | two groups among 174 ATT&CK group profiles (IDF weights over all profiles) | 1.88 ms |

## Pipeline

| Operation | Result |
|---|---|
| Full build from the local cache (`--offline`): ATT&CK (884 records kept) and KEV (1,826 records) | 1.33 s |
| Live download of the KEV catalogue (1.94 MB) through the HTTPS allowlist | completed; time depends on the network |

## Dataset and site size

| File | Size |
|---|---|
| `cves.json` | 1.2 MB |
| `attack.json` | 265 KB |
| `convergence.json` | 157 KB |
| `scenarios.json` | 48 KB |
| `manifest.json` | 4 KB |
| Whole static export (`onyx-web/out`) | 15 MB, of which Pyodide 12 MB, Next.js assets 1.2 MB, data 1.7 MB |

GitHub Pages allows a published site of up to 1 GB, so the site uses about 1.5% of the limit.

The EPSS and Feodo Tracker hosts could not be reached from the measurement environment, so `indicators.json` was empty and EPSS fields were absent; with them, the dataset grows by an estimated few hundred kilobytes. This estimate is not measured.

## Engine in the browser (Pyodide)

Cold start of the in-browser engine in headless Chromium against a local static server, from the click on "Recalculate with the Python engine" until the page reports "Python engine ready", three runs:

| Run | Time to engine ready |
|---|---|
| 1 | 2391 ms |
| 2 | 2400 ms |
| 3 | 2417 ms |

The first recomputed result appeared at about 2.40 to 2.43 s. Later recalculations reuse the running worker. On a real connection, add the time to download about 12 MB once; the browser caches it afterwards. The precomputed results are visible before the engine starts, so the page is usable immediately.

## How to reproduce

```bash
# engine
python - <<'PY'
import json, statistics, time
from onyx_core.intel.bridge import handle
req = json.dumps({"op": "score", "type": "ipv4", "observations": [
    {"source": s, "last_seen": "2026-12-14T00:00:00Z"} for s in
    ["abuse_ch_feodo", "demo-sandbox-lab", "demo-honeypot-net", "demo-sector-isac", "demo-national-cert"]],
    "now": "2026-12-15T00:00:00Z"})
t = []
for _ in range(2000):
    a = time.perf_counter(); handle(req); t.append(time.perf_counter() - a)
print(f"median {statistics.median(t) * 1000:.3f} ms")
PY

# pipeline
time python -m onyx_pipeline build --offline --out /tmp/data
du -sh onyx-web/out onyx-web/out/pyodide
```
