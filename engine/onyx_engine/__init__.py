"""ONYX intelligence engine (pure Python, standard library only).

Modules:
    indicators   canonicalization, refanging, type detection
    model        parameters of the scoring model, each with its reason
    scoring      explainable, lineage-aware indicator scoring
    bridge       JSON entry point used by the browser (Pyodide)
    history      score timeline with reasons for each change
    convergence  frequency-weighted behavioral similarity between actors

These modules import nothing outside the standard library, so they run
unchanged in the API, in the data pipeline and in the browser (Pyodide).
"""

from onyx_engine.scoring import ALGORITHM_VERSION

__all__ = ["ALGORITHM_VERSION"]
