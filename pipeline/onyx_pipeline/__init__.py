"""ONYX OSINT pipeline.

Collects records from authorised, documented open sources, validates them as
untrusted input, normalises and deduplicates them, keeps provenance for every
value, and writes a static dataset that the public edition and the API share.

The pipeline never executes collected content and never contacts the
infrastructure an indicator points to. It only downloads the publishers'
own feeds over HTTPS, from an explicit host allowlist.
"""

SCHEMA_VERSION = "1.0.0"
