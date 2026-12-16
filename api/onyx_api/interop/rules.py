"""Detection rules (Sigma and YARA) from validated indicators. Standard library only.

Ported from the prototype's ``onyx-analyzers`` package (2026). It turns a set of indicators into
rules that SOC tooling can load:

* Sigma rules (YAML text), one per telemetry category: DNS queries for domains, network
  connections for IP addresses, proxy logs for URLs and file events for hashes.
* One YARA rule that combines string matches (domains, URLs, IPs) with file-hash conditions.

Nothing here contacts a network or reads a file. Every value is validated and escaped before it
reaches a rule, so a hostile indicator cannot inject rule syntax. The output is conservative text;
the tests check its structure and escaping, not a run inside a Sigma backend or a YARA engine.
"""

from __future__ import annotations

import ipaddress
import re
import uuid
from collections.abc import Iterable
from datetime import date
from typing import Any

# Fixed namespace: the same input always gives the same rule id.
_NS = uuid.UUID("6f0b8a52-4f3a-4b9e-9a55-0e11a0c7e001")
_HASH_LEN = {"md5": 32, "sha1": 40, "sha256": 64}
_TECHNIQUE = re.compile(r"^T\d{4}(\.\d{3})?$")
_DOMAIN = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_URL = re.compile(r"^https?://[^\s'\"<>\\]{1,2000}$", re.IGNORECASE)
_LEVELS = {"low", "medium", "high", "critical"}
_KINDS = ("domain", "ipv4", "ipv6", "url", "md5", "sha1", "sha256")

# Documentation ranges (RFC 5737, RFC 3849). The public demo uses only these, so they must
# produce rules; private, loopback and other reserved addresses never do.
_DOCUMENTATION = tuple(
    ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")
)


def _usable_ip(value: str, version: int) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if ip.version != version:
        return False
    return ip.is_global or any(ip in net for net in _DOCUMENTATION)


def _slug(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    return (s or "threat")[:48]


def _yaml_str(s: str) -> str:
    """Single-quoted YAML scalar: the only escape is a doubled quote; whitespace is folded."""
    return "'" + " ".join(str(s).split()).replace("'", "''") + "'"


def _yara_str(s: str) -> str:
    out = []
    for ch in s:
        if ch in '\\"':
            out.append("\\" + ch)
        elif ord(ch) < 32 or ord(ch) > 126:
            out.append(f"\\x{ord(ch):02x}" if ord(ch) < 256 else "?")
        else:
            out.append(ch)
    return "".join(out)


def sanitize_indicators(iocs: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    """Group valid indicator values by kind and drop malformed or unusable ones."""
    out: dict[str, set[str]] = {k: set() for k in _KINDS}
    for i in iocs:
        t, v = str(i.get("type", "")).lower(), str(i.get("value", "")).strip()
        if t in ("domain", "hostname") and _DOMAIN.match(v.lower()):
            out["domain"].add(v.lower())
        elif t in ("ip", "ipv4") and _usable_ip(v, 4):
            out["ipv4"].add(v)
        elif t == "ipv6" and _usable_ip(v, 6):
            out["ipv6"].add(str(ipaddress.ip_address(v)))
        elif t == "url" and _URL.match(v):
            out["url"].add(v)
        elif t in _HASH_LEN and re.fullmatch(rf"[0-9a-fA-F]{{{_HASH_LEN[t]}}}", v):
            out[t].add(v.lower())
    return {k: sorted(v) for k, v in out.items() if v}


def _tags(techniques: Iterable[str]) -> list[str]:
    return sorted({"attack." + t.lower() for t in (str(x).upper() for x in techniques) if _TECHNIQUE.match(t)})


def _sigma(
    rule_key: str,
    title: str,
    desc: str,
    logsource: dict[str, str],
    detection: dict[str, list[str]],
    tags: list[str],
    level: str,
    today: str,
    refs: list[str],
) -> dict[str, str]:
    rule_id = str(uuid.uuid5(_NS, rule_key))
    lines = [
        f"title: {_yaml_str(title)}",
        f"id: {rule_id}",
        "status: experimental",
        f"description: {_yaml_str(desc)}",
        "references:" if refs else "references: []",
        *[f"    - {_yaml_str(r)}" for r in refs],
        "author: ONYX CTI",
        f"date: {today}",
    ]
    if tags:
        lines += ["tags:"] + [f"    - {t}" for t in tags]
    lines += ["logsource:"] + [f"    {k}: {v}" for k, v in logsource.items()]
    lines += ["detection:", "    selection:"]
    for field, values in detection.items():
        lines.append(f"        {field}:")
        lines += [f"            - {_yaml_str(v)}" for v in values]
    lines += [
        "    condition: selection",
        "falsepositives:",
        "    - Legitimate use of a shared or recycled indicator",
        f"level: {level}",
    ]
    return {"rule_id": rule_id, "text": "\n".join(lines) + "\n"}


def generate_sigma(
    name: str,
    indicators: dict[str, list[str]],
    techniques: Iterable[str] = (),
    level: str | None = "high",
    references: Iterable[str] = (),
    today: str | None = None,
) -> list[dict[str, str]]:
    level = level if level in _LEVELS else "medium"
    today = today or date.today().strftime("%Y/%m/%d")
    tags = _tags(techniques)
    refs = [r for r in references if re.match(r"^https?://\S+$", r)]
    base = f"ONYX {name}"
    ips = indicators.get("ipv4", []) + indicators.get("ipv6", [])
    specs: list[tuple[str, list[str], str, dict[str, str], str]] = [
        ("domain", indicators.get("domain", []), "DNS query to", {"category": "dns"}, "QueryName|endswith"),
        ("ip", ips, "Connection to", {"category": "network_connection", "product": "windows"}, "DestinationIp"),
        ("url", indicators.get("url", []), "Web request to", {"category": "proxy"}, "c-uri|contains"),
    ]
    rules = []
    for kind, vals, verb, logsource, field in specs:
        if vals:
            rules.append(
                _sigma(
                    f"{name}|{kind}|{','.join(vals)}",
                    f"{base} - {verb} known {kind} indicators",
                    f"Detects {kind} indicators that ONYX CTI lists for {name}.",
                    logsource,
                    {field: vals},
                    tags,
                    level,
                    today,
                    refs,
                )
            )
    hashes = [f"{k.upper()}={h}" for k in ("md5", "sha1", "sha256") for h in indicators.get(k, [])]
    if hashes:
        rules.append(
            _sigma(
                f"{name}|hash|{','.join(hashes)}",
                f"{base} - File with known hash",
                f"Detects files whose hash ONYX CTI lists for {name}.",
                {"category": "file_event", "product": "windows"},
                {"Hashes|contains": hashes},
                tags,
                level,
                today,
                refs,
            )
        )
    return rules


def generate_yara(
    name: str, indicators: dict[str, list[str]], techniques: Iterable[str] = (), today: str | None = None
) -> str | None:
    strings = (
        [("dom", v) for v in indicators.get("domain", [])]
        + [("url", v) for v in indicators.get("url", [])]
        + [("ip", v) for v in indicators.get("ipv4", []) + indicators.get("ipv6", [])]
    )
    hashes = [(k, h) for k in ("md5", "sha1", "sha256") for h in indicators.get(k, [])]
    if not strings and not hashes:
        return None
    rid = uuid.uuid5(_NS, f"yara|{name}|{strings}|{hashes}")
    rule = f"ONYX_{_slug(name)}_{rid.hex[:8]}"
    attack = ",".join(sorted(t for t in (str(x).upper() for x in techniques) if _TECHNIQUE.match(t)))
    out = ['import "hash"\n'] if hashes else []
    out += [
        f"rule {rule}",
        "{",
        "    meta:",
        '        author = "ONYX CTI"',
        f'        threat = "{_yara_str(name)}"',
        f'        date = "{today or date.today().isoformat()}"',
        f'        id = "{rid}"',
        f'        attack = "{attack}"',
    ]
    conds = []
    if strings:
        out.append("    strings:")
        for n, (_kind, v) in enumerate(strings):
            out.append(f'        $s{n} = "{_yara_str(v)}" ascii wide nocase')
        conds.append("any of ($s*)")
    conds += [f'hash.{k}(0, filesize) == "{h}"' for k, h in hashes]
    out += ["    condition:", "        " + "\n        or ".join(conds), "}"]
    return "\n".join(out) + "\n"


def generate_rules(
    name: str,
    iocs: Iterable[dict[str, Any]],
    techniques: Iterable[str] = (),
    level: str = "high",
    references: Iterable[str] = (),
    today: str | None = None,
) -> dict[str, Any]:
    ind = sanitize_indicators(iocs)
    techniques = list(techniques)
    return {
        "threat": name,
        "indicator_counts": {k: len(v) for k, v in ind.items()},
        "sigma": generate_sigma(name, ind, techniques, level=level, references=references, today=today),
        "yara": generate_yara(name, ind, techniques, today=today),
    }
