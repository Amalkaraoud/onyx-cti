"""Report analysis: IoC extraction and SciBERT technique suggestions. Nothing is stored.

The model is optional. Without ``ONYX_NLP_MODEL_DIR`` (a free hosting tier has
too little memory for it) these routes answer 503 and the rest of the API works.
"""

from __future__ import annotations

import os
import threading
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/api/nlp", tags=["nlp"])

# One inference at a time: the model is CPU-bound, so parallel requests would only queue inside it.
_busy = threading.Lock()


class AnalyzeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=20_000)
    threshold: float = Field(default=0.95, ge=0.5, le=0.999)


@lru_cache(maxsize=1)
def _load(model_dir: str) -> Any:
    from onyx_nlp.classifier import Classifier

    return Classifier(model_dir)


def get_classifier() -> Any:
    model_dir = os.environ.get("ONYX_NLP_MODEL_DIR", "").strip()
    if not model_dir:
        raise HTTPException(503, "report analysis is not enabled on this server: see docs/scibert.md")
    try:
        return _load(model_dir)
    except Exception as exc:  # missing package or files: the cause stays in the server log
        raise HTTPException(503, "the analysis model could not be loaded") from exc


@router.post("/analyze")
def analyze(body: AnalyzeIn) -> dict[str, Any]:
    """Indicators found by rules, and ATT&CK techniques suggested by SciBERT for an analyst to check."""
    classifier = get_classifier()
    if not _busy.acquire(timeout=10):
        raise HTTPException(429, "the analyser is busy, try again", headers={"Retry-After": "10"})
    try:
        result: dict[str, Any] = classifier.analyze(body.text, body.threshold)
    finally:
        _busy.release()
    return result
