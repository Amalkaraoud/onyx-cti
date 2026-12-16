"""Sentence splitting. The classifier was trained on sentences and phrases, not whole reports."""

from __future__ import annotations

import re

_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(\[])|\n+")
MAX_SENTENCES = 200


def sentences(text: str) -> list[str]:
    parts = (p.strip() for p in _BOUNDARY.split(text))
    return [p for p in parts if len(p.split()) >= 3][:MAX_SENTENCES]
