# Architecture decision records

Short records of decisions that shape the code, in the format: context, decision, consequences.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-static-site-on-github-pages.md) | Host the public edition as a static site on GitHub Pages | Accepted |
| [0002](0002-pyodide-same-engine.md) | Run the real Python engine in the browser with Pyodide | Accepted |
| [0003](0003-dataset-built-in-ci.md) | Build the dataset in CI and never commit it | Accepted |
| [0004](0004-lineage-corroboration.md) | Count corroboration by independent lineage, freshness by observation time | Accepted, partly superseded by 0006 |
| [0005](0005-seed-fallback-and-documentation-addresses.md) | Turn off silent seed data and use documentation addresses for examples | Accepted |
| [0006](0006-independent-public-scoring-model.md) | Give the public edition its own scoring model, independent of the original engines | Accepted |
