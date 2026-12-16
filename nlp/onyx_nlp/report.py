"""Adds the "report" operation to the in-browser engine: everything except the neural network."""

from __future__ import annotations

import json
from collections.abc import Callable

from .iocs import extract
from .text import sentences

MAX_CHARACTERS = 20_000


def handle_with_reports(engine: Callable[[str], str]) -> Callable[[str], str]:
    def handle(message: str) -> str:
        request = json.loads(message)
        if request.get("op") != "report":
            return engine(message)
        text = str(request.get("text", ""))[:MAX_CHARACTERS]
        return json.dumps({"ok": True, "result": {"indicators": extract(text), "sentences": sentences(text)}})

    return handle
