# ADR 0002: Run the same Python engine in the API and the browser

Date: 2026-12-15. Status: accepted.

## Context

The Signal Lab lets visitors change the evidence and watch the score move, with
no server call. Rewriting the engine in TypeScript would create a second
implementation that can drift from the Python one, and the demonstration would
then prove nothing about the code that scores indicators in the API.

## Decision

- `onyx_engine` imports only the Python standard library. A test fails if a module
  imports anything else.
- The build copies its files into `web/public/engines/` with a SHA-256 manifest,
  and a self-hosted Pyodide runtime runs them in a Web Worker.
- The API imports the same package. Scores are never stored; they are computed
  on each request from observations and decisions.

## Consequences

- A score on a page, in an API response and in a test comes from the same code.
- First use of the Signal Lab downloads about 12 MB (Pyodide), then it is cached.
  Precomputed curves are shown while the runtime loads.
- The site CSP must allow `'wasm-unsafe-eval'`. Pyodide is self-hosted: no CDN request.
- Pyodide is distributed under the Mozilla Public License 2.0; its notice is kept
  in `NOTICE`.
