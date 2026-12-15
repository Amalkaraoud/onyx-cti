"""ONYX CTI database services package.

Storage clients are imported lazily (PEP 562) so that the pure scoring engines in
this package (``decay_engine``, ``confidence_composite``) can be imported without
installing Elasticsearch, MongoDB or Redis drivers. This keeps the engines usable
from the public edition (WebAssembly) and from lightweight tools.

When ``STANDALONE_MODE=true`` the in-memory stand-ins are returned instead of the
real clients.
"""

from __future__ import annotations

import importlib
import os
from typing import Any

__all__ = ["ElasticsearchService", "MongoDBService", "RedisService"]

_REAL = {
    "ElasticsearchService": ("onyx_core.services.elasticsearch", "ElasticsearchService"),
    "MongoDBService": ("onyx_core.services.mongodb", "MongoDBService"),
    "RedisService": ("onyx_core.services.redis", "RedisService"),
}
_STANDALONE = {
    "ElasticsearchService": ("onyx_core.services.standalone", "MockElasticsearchService"),
    "MongoDBService": ("onyx_core.services.standalone", "MockMongoDBService"),
    "RedisService": ("onyx_core.services.standalone", "MockRedisService"),
}


def __getattr__(name: str) -> Any:
    table = _STANDALONE if os.environ.get("STANDALONE_MODE") == "true" else _REAL
    if name not in table:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr = table[name]
    value = getattr(importlib.import_module(module_name), attr)
    globals()[name] = value
    return value
