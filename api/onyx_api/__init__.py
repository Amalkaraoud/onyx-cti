"""ONYX CTI Community REST API.

The API stores indicators, observations, analyst decisions, known exploited
vulnerabilities and ATT&CK groups in a relational database (PostgreSQL in
production, SQLite in tests). Every score it returns is computed on request by
:mod:`onyx_engine`, the same code the browser runs, so a stored indicator is
never shown with a stale score.
"""

__version__ = "1.0.0"
