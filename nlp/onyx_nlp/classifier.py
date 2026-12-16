"""SciBERT inference with ONNX Runtime.

The weights are the single-label model published by the TRAM project of MITRE's
Center for Threat-Informed Defense (Apache-2.0): SciBERT fine-tuned to 50 ATT&CK
techniques. ONYX integrates, converts, quantises and evaluates it; ONYX did not
train it. Because the model has no "none of these" class, every sentence gets
*some* technique, so a suggestion is only reported above a confidence threshold.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .iocs import extract
from .text import sentences

# Chosen on one half of the evaluation data and reported on the other: docs/scibert.md.
DEFAULT_THRESHOLD = 0.95
MAX_TOKENS = 128
TECHNIQUES: list[dict[str, str]] = json.loads((Path(__file__).parent / "techniques.json").read_text("utf-8"))


class ModelUnavailable(RuntimeError):
    """The optional packages or the model files are not installed."""


class Classifier:
    def __init__(self, model_dir: str | Path) -> None:
        directory = Path(model_dir)
        model, vocabulary = directory / "model_quantized.onnx", directory / "tokenizer.json"
        if not model.is_file() or not vocabulary.is_file():
            raise ModelUnavailable(f"no model in {directory}: run nlp/tools/build_model.py")
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise ModelUnavailable('install the model extra: pip install -e "./nlp[model]"') from exc
        self._np = np
        self._session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
        self._tokenizer = Tokenizer.from_file(str(vocabulary))
        self._tokenizer.enable_truncation(MAX_TOKENS)

    def _run(self, sentence: str) -> tuple[Any, Any]:
        np = self._np
        enc = self._tokenizer.encode(sentence)
        logits, embedding = self._session.run(
            ["logits", "embedding"],
            {
                "input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
                "token_type_ids": np.array([enc.type_ids], dtype=np.int64),
            },
        )
        return logits[0], embedding[0]

    def predict(self, sentence: str, top: int = 3) -> list[dict[str, Any]]:
        """The ``top`` most likely techniques with softmax scores (not calibrated probabilities)."""
        np = self._np
        logits, _ = self._run(sentence)
        scores = np.exp(logits - logits.max())
        scores /= scores.sum()
        order = np.argsort(-scores)[:top]
        return [{**TECHNIQUES[i], "score": round(float(scores[i]), 4)} for i in order]

    def embed(self, text: str) -> Any:
        """A unit-length 768-dimension vector: the mean of the sentence vectors."""
        np = self._np
        parts = sentences(text) or [text]
        vector = np.mean([self._run(p)[1] for p in parts], axis=0)
        return vector / (np.linalg.norm(vector) or 1.0)

    def similarity(self, first: str, second: str) -> float:
        return float(self.embed(first) @ self.embed(second))

    def analyze(self, text: str, threshold: float = DEFAULT_THRESHOLD) -> dict[str, Any]:
        """Indicators (rules) plus, per technique, the best supporting sentence (SciBERT)."""
        best: dict[str, dict[str, Any]] = {}
        analysed = sentences(text)
        for sentence in analysed:
            suggestion = self.predict(sentence, top=1)[0]
            if suggestion["score"] < threshold:
                continue
            if suggestion["score"] > best.get(suggestion["id"], {}).get("score", 0):
                best[suggestion["id"]] = {**suggestion, "sentence": sentence}
        return {
            "indicators": extract(text),
            "techniques": sorted(best.values(), key=lambda s: -s["score"]),
            "sentences": len(analysed),
            "threshold": threshold,
        }
