"""ONYX intelligence engine (pure Python, standard library only).

Modules:
    indicators   canonicalization, refanging, type detection
    scoring      explainable, lineage-aware indicator scoring (v2)
    history      score timeline with reasons for each change
    convergence  frequency-weighted behavioral similarity between actors

These modules import nothing outside the standard library and the two original
engines, so they run unchanged in the API, in the data pipeline and in the
browser (Pyodide) for the public edition.
"""

from onyx_core.intel.scoring import ALGORITHM_VERSION

__all__ = ["ALGORITHM_VERSION"]
