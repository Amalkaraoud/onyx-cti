"""MITRE ATT&CK Enterprise STIX bundle -> techniques and groups with their techniques."""

from __future__ import annotations

from typing import Any

from ..validate import (
    ATTACK_GROUP_RE,
    ATTACK_TECHNIQUE_RE,
    RecordError,
    prose,
    text,
    utc_iso,
)

MAX_OBJECTS = 200_000


def _external_id(obj: dict[str, Any]) -> tuple[str | None, str | None]:
    for ref in obj.get("external_references") or []:
        if isinstance(ref, dict) and ref.get("source_name") == "mitre-attack":
            ext = ref.get("external_id")
            url = ref.get("url")
            return (ext if isinstance(ext, str) else None, url if isinstance(url, str) else None)
    return None, None


def _active(obj: dict[str, Any]) -> bool:
    return not obj.get("revoked") and not obj.get("x_mitre_deprecated")


def parse(bundle: Any) -> tuple[dict[str, Any], int]:
    """Return ({"techniques", "groups", "attack_version"}, rejected_count)."""
    if not isinstance(bundle, dict) or bundle.get("type") != "bundle":
        raise RecordError("not a STIX bundle")
    objects = bundle.get("objects")
    if not isinstance(objects, list) or not objects:
        raise RecordError("bundle has no objects")
    if len(objects) > MAX_OBJECTS:
        raise RecordError("bundle is unreasonably large")

    rejected = 0
    techniques: dict[str, dict[str, Any]] = {}
    stix_to_technique: dict[str, str] = {}
    groups: dict[str, dict[str, Any]] = {}
    stix_to_group: dict[str, str] = {}
    uses: list[tuple[str, str]] = []
    version = None
    matrix_modified = None
    copyright_statement = ""
    tactic_order: list[str] = []
    tactic_objs: dict[str, dict[str, str]] = {}

    for obj in objects:
        if not isinstance(obj, dict):
            rejected += 1
            continue
        kind = obj.get("type")
        try:
            if kind == "x-mitre-collection":
                version = text(obj.get("x_mitre_version"), 20) or version
            elif kind == "x-mitre-matrix" and _active(obj):
                matrix_modified = utc_iso(obj.get("modified"), field="modified")
                refs = obj.get("tactic_refs")
                tactic_order = [r for r in refs if isinstance(r, str)] if isinstance(refs, list) else []
            elif kind == "marking-definition":
                definition = obj.get("definition")
                if isinstance(definition, dict):
                    copyright_statement = text(definition.get("statement"), 300)
            elif kind == "x-mitre-tactic" and _active(obj):
                ta_id, url = _external_id(obj)
                short = text(obj.get("x_mitre_shortname"), 60)
                if ta_id and short:
                    tactic_objs[str(obj.get("id"))] = {
                        "id": text(ta_id, 10),
                        "shortname": short,
                        "name": text(obj.get("name"), 80, required=True, field="name"),
                    }
            elif kind == "attack-pattern" and _active(obj):
                tid, url = _external_id(obj)
                if not tid or not ATTACK_TECHNIQUE_RE.match(tid):
                    raise RecordError("technique without a valid ATT&CK id")
                tactics = sorted(
                    {
                        p["phase_name"]
                        for p in obj.get("kill_chain_phases") or []
                        if isinstance(p, dict)
                        and p.get("kill_chain_name") == "mitre-attack"
                        and isinstance(p.get("phase_name"), str)
                        and len(p["phase_name"]) < 60
                    }
                )
                techniques[tid] = {
                    "id": tid,
                    "name": text(obj.get("name"), 120, required=True, field="name"),
                    "tactics": tactics,
                    "subtechnique": bool(obj.get("x_mitre_is_subtechnique")),
                    "url": url if url and url.startswith("https://attack.mitre.org/") else None,
                }
                stix_to_technique[str(obj.get("id"))] = tid
            elif kind == "intrusion-set" and _active(obj):
                gid, url = _external_id(obj)
                if not gid or not ATTACK_GROUP_RE.match(gid):
                    raise RecordError("group without a valid ATT&CK id")
                aliases = [text(a, 80) for a in (obj.get("aliases") or []) if isinstance(a, str)]
                name = text(obj.get("name"), 120, required=True, field="name")
                groups[gid] = {
                    "id": gid,
                    "name": name,
                    "aliases": [a for a in dict.fromkeys(aliases) if a and a != name][:20],
                    "description": prose(obj.get("description")),
                    "modified": utc_iso(obj.get("modified"), field="modified"),
                    "url": url if url and url.startswith("https://attack.mitre.org/") else None,
                    "techniques": [],
                }
                stix_to_group[str(obj.get("id"))] = gid
            elif kind == "relationship" and obj.get("relationship_type") == "uses" and _active(obj):
                src, dst = obj.get("source_ref"), obj.get("target_ref")
                if (
                    isinstance(src, str)
                    and isinstance(dst, str)
                    and src.startswith("intrusion-set--")
                    and dst.startswith("attack-pattern--")
                ):
                    uses.append((src, dst))
        except RecordError:
            rejected += 1

    for src, dst in uses:
        gid, tid = stix_to_group.get(src), stix_to_technique.get(dst)
        if gid and tid:
            groups[gid]["techniques"].append(tid)
    for g in groups.values():
        g["techniques"] = sorted(set(g["techniques"]))

    if not techniques or not groups:
        raise RecordError("bundle contains no usable techniques or groups")
    ordered = [tactic_objs[r] for r in tactic_order if r in tactic_objs]
    ordered += [t for k, t in tactic_objs.items() if k not in tactic_order]
    return {
        "attack_version": version,
        "matrix_modified": matrix_modified,
        "copyright": copyright_statement,
        "tactics": ordered,
        "techniques": dict(sorted(techniques.items())),
        "groups": sorted(groups.values(), key=lambda g: g["name"].lower()),
    }, rejected
