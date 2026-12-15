# ADR 0002: Run the real Python engine in the browser with Pyodide

Date: 2026-12-15. Status: accepted.

## Context

The Signal Lab lets visitors change the evidence and watch the score move. Precomputing every combination is impossible, and there is no server (ADR 0001). Rewriting the engine in TypeScript would create a second implementation that can drift from the Python one, and the demo would then prove nothing about the real code.

## Decision

The engine files under `onyx-core/onyx_core/intel/` are copied at build time into `public/engines/`, with a package marker written by the build script and a manifest of their SHA-256. Since algorithm 3.0.0 no file from `onyx_core/services/` is shipped ([ADR 0006](0006-independent-public-scoring-model.md)). A self-hosted Pyodide runtime (`pyodide` npm package, copied into `public/pyodide/`) runs them inside a Web Worker. The page talks to the worker with the JSON protocol of `bridge.handle` (`version`, `score`, `timeline`, `compare`). The engine code stays standard-library only so that it loads without extra wheels.

## Consequences

- The scores in the browser come from the same code as the pipeline and the tests.
- First use downloads about 12 MB (Pyodide), cached afterwards. Measured cold start in Chromium on a local server: about 2.4 s before the first recomputed result, excluding download time ([benchmark](../benchmark.md)). The precomputed curves are shown immediately so the page is usable before the engine is ready.
- The CSP must allow `'wasm-unsafe-eval'`.
- Pyodide is self-hosted, so there is no request to a CDN.
- Any new engine dependency outside the standard library would need a Pyodide-compatible wheel. A test keeps the engine imports to the standard library.
