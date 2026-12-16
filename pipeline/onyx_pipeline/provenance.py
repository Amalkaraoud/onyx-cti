"""Source registry: what each source is, under which terms we may republish it."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceInfo:
    id: str
    name: str
    publisher: str
    url: str
    homepage: str
    license: str
    terms_url: str
    attribution: str
    republish: bool
    terms_checked_on: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SourceRun:
    """What happened when the pipeline read one source."""

    source: SourceInfo
    status: str = "pending"  # ok | unavailable | skipped
    retrieved_at: str | None = None
    raw_sha256: str | None = None
    raw_bytes: int = 0
    records: int = 0
    rejected: int = 0
    detail: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in asdict(self).items() if k != "source"}
        d["source"] = self.source.to_dict()
        return d


ATTACK = SourceInfo(
    id="mitre-attack",
    name="MITRE ATT&CK Enterprise (STIX 2.1)",
    publisher="The MITRE Corporation",
    url="https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json",
    homepage="https://attack.mitre.org/",
    license="ATT&CK Terms of Use (royalty-free, attribution required)",
    terms_url="https://attack.mitre.org/resources/legal-and-branding/terms-of-use/",
    attribution=(
        "© The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation."
    ),
    republish=True,
    terms_checked_on="2026-12-15",
)

KEV = SourceInfo(
    id="cisa-kev",
    name="CISA Known Exploited Vulnerabilities catalog",
    publisher="Cybersecurity and Infrastructure Security Agency (CISA)",
    url="https://raw.githubusercontent.com/cisagov/kev-data/main/known_exploited_vulnerabilities.json",
    homepage="https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
    license="CC0 1.0",
    terms_url="https://github.com/cisagov/kev-data/blob/main/LICENSE",
    attribution="Source: CISA Known Exploited Vulnerabilities catalog (CC0 1.0).",
    republish=True,
    terms_checked_on="2026-12-15",
)

EPSS = SourceInfo(
    id="first-epss",
    name="FIRST Exploit Prediction Scoring System (EPSS)",
    publisher="Forum of Incident Response and Security Teams (FIRST)",
    url="https://api.first.org/data/v1/epss",
    homepage="https://www.first.org/epss/",
    license="Free to use; attribution requested by FIRST",
    terms_url="https://www.first.org/epss/",
    attribution="See EPSS at https://www.first.org/epss",
    republish=True,
    terms_checked_on="2026-12-15",
)

FEODO = SourceInfo(
    id="feodotracker",
    name="abuse.ch Feodo Tracker botnet C2 IP blocklist",
    publisher="abuse.ch",
    url="https://feodotracker.abuse.ch/downloads/ipblocklist.json",
    homepage="https://feodotracker.abuse.ch/",
    license="CC0 (per abuse.ch terms of service for Feodo Tracker)",
    terms_url="https://abuse.ch/terms-of-use/",
    attribution="Source: abuse.ch Feodo Tracker.",
    republish=True,
    terms_checked_on="2026-12-15",
    notes=(
        "Other abuse.ch feeds (URLhaus, ThreatFox, MalwareBazaar) are not CC0: "
        "they restrict commercial use and derivative works, so the public "
        "dataset does not include them."
    ),
)

REGISTRY: dict[str, SourceInfo] = {s.id: s for s in (ATTACK, KEV, EPSS, FEODO)}

# Hosts the fetcher may contact. Nothing else, ever.
ALLOWED_HOSTS = frozenset(
    {
        "raw.githubusercontent.com",
        "api.first.org",
        "feodotracker.abuse.ch",
    }
)
