"""STIX 2.1 objects and a MISP event from scored indicators. Standard library only.

Ported from the prototype's ``onyx-connectors`` package (2026). The prototype also pushed bundles
to TAXII, MISP and Splunk servers. Those senders are retired: the platform now publishes a
read-only TAXII 2.1 collection that partner tools pull from (see ``routers/interop.py``), so the
API never opens outbound connections to an address that a caller supplies.

Ids are deterministic: the same (kind, value) always gives the same STIX id, so a partner that
imports twice updates one object instead of creating a duplicate.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import Any

SPEC = "2.1"
_NS = uuid.UUID("0a7d6f3e-2b1c-4e55-8c1e-5d9c2b7a0c11")

# TLP:WHITE as predefined by the STIX 2.1 specification (section 7.2.1.4). The public demo only
# holds synthetic indicators and public catalogues, so its exports carry TLP:WHITE.
TLP_WHITE: dict[str, Any] = {
    "type": "marking-definition",
    "spec_version": SPEC,
    "id": "marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9",
    "created": "2017-01-20T00:00:00.000Z",
    "definition_type": "tlp",
    "name": "TLP:WHITE",
    "definition": {"tlp": "white"},
}

IDENTITY: dict[str, Any] = {
    "type": "identity",
    "spec_version": SPEC,
    "id": f"identity--{uuid.uuid5(_NS, 'onyx-cti')}",
    "created": "2026-04-01T00:00:00.000Z",
    "modified": "2026-04-01T00:00:00.000Z",
    "name": "ONYX CTI",
    "identity_class": "system",
    "object_marking_refs": [TLP_WHITE["id"]],
}

# STIX patterning for the kinds the engine supports. JA3 and CVE have no indicator pattern in
# STIX 2.1, so they are left out of exports (docs/limitations.md says so).
_PATTERN = {
    "ipv4": "[ipv4-addr:value = '{v}']",
    "ipv6": "[ipv6-addr:value = '{v}']",
    "domain": "[domain-name:value = '{v}']",
    "url": "[url:value = '{v}']",
    "email": "[email-addr:value = '{v}']",
    "md5": "[file:hashes.MD5 = '{v}']",
    "sha1": "[file:hashes.'SHA-1' = '{v}']",
    "sha256": "[file:hashes.'SHA-256' = '{v}']",
}
_MISP_TYPE = {
    "ipv4": "ip-dst",
    "ipv6": "ip-dst",
    "domain": "domain",
    "url": "url",
    "email": "email-src",
    "md5": "md5",
    "sha1": "sha1",
    "sha256": "sha256",
}
_NETWORK = {"ipv4", "ipv6", "domain", "url"}
# Freshness states that still describe current activity. The others are exported as history.
ACTIONABLE = ("valid", "degrading")


def stix_time(iso: str | None) -> str | None:
    """API timestamps (``2026-12-16T01:02:03.456789Z``) as STIX timestamps with milliseconds."""
    if not iso:
        return None
    head, _, frac = iso.rstrip("Z").partition(".")
    return f"{head}.{(frac + '000')[:3]}Z"


def indicator_id(kind: str, value: str) -> str:
    return f"indicator--{uuid.uuid5(_NS, f'{kind}|{value}')}"


def exportable(kind: str, value: str) -> bool:
    # A quote or backslash could break out of the pattern string; such values are not exported.
    return kind in _PATTERN and bool(value) and "'" not in value and "\\" not in value


def indicator_object(item: dict[str, Any]) -> dict[str, Any] | None:
    """One STIX Indicator from an API indicator (summary fields plus timestamps)."""
    kind, value = str(item.get("kind", "")), str(item.get("value", ""))
    if not exportable(kind, value):
        return None
    created = stix_time(item.get("created_at")) or IDENTITY["created"]
    modified = stix_time(item.get("modified_at")) or created
    state = str(item.get("state", ""))
    obj: dict[str, Any] = {
        "type": "indicator",
        "spec_version": SPEC,
        "id": indicator_id(kind, value),
        "created": created,
        "modified": max(created, modified),
        "created_by_ref": IDENTITY["id"],
        "name": (item.get("title") or f"{kind}: {value}")[:200],
        "pattern": _PATTERN[kind].format(v=value),
        "pattern_type": "stix",
        "valid_from": stix_time(item.get("valid_from")) or created,
        "indicator_types": ["malicious-activity" if state in ACTIONABLE else "anomalous-activity"],
        "labels": sorted(str(t) for t in item.get("tags", []))[:20],
        "object_marking_refs": [TLP_WHITE["id"]],
        "x_onyx_score": item.get("score"),
        "x_onyx_state": state,
        "x_onyx_independent_lineages": item.get("independent_lineages"),
        "x_onyx_synthetic": bool(item.get("synthetic")),
    }
    score = item.get("score")
    if isinstance(score, int) and 0 <= score <= 100:
        obj["confidence"] = score  # STIX native 0-100 field: here the ONYX composite score
    if item.get("summary"):
        obj["description"] = str(item["summary"])[:1000]
    return obj


def bundle(items: Iterable[dict[str, Any]]) -> dict[str, Any]:
    objects = [o for o in (indicator_object(i) for i in items) if o is not None]
    return {
        "type": "bundle",
        "id": f"bundle--{uuid.uuid4()}",
        "objects": [TLP_WHITE, IDENTITY, *objects],
    }


def misp_event(name: str, items: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """A MISP event in the JSON format that MISP imports from a file (Events > Import)."""
    attrs, seen = [], set()
    for i in items:
        kind, value = str(i.get("kind", "")), str(i.get("value", ""))
        if kind in _MISP_TYPE and value and (kind, value) not in seen:
            seen.add((kind, value))
            attrs.append(
                {
                    "type": _MISP_TYPE[kind],
                    "category": "Network activity" if kind in _NETWORK else "Payload delivery",
                    "value": value,
                    "to_ids": str(i.get("state", "")) in ACTIONABLE,
                    "comment": f"ONYX score {i.get('score')} ({i.get('state')})",
                }
            )
    return {
        "Event": {
            "info": f"ONYX CTI - {name}"[:255],
            "threat_level_id": "2",
            "analysis": "1",
            "distribution": "0",
            "Tag": [{"name": "tlp:white"}],
            "Attribute": attrs,
        }
    }
