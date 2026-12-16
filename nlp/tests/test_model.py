"""Integration tests of the real model. Skipped when it has not been built."""

import os
from pathlib import Path

import pytest

from onyx_nlp.classifier import TECHNIQUES, Classifier, ModelUnavailable

MODEL = Path(os.environ.get("ONYX_NLP_MODEL_DIR", Path(__file__).parents[1] / "model"))


def test_fifty_distinct_techniques():
    assert len({t["id"] for t in TECHNIQUES}) == 50


def test_missing_model_is_reported_clearly(tmp_path):
    with pytest.raises(ModelUnavailable, match="build_model.py"):
        Classifier(tmp_path)


@pytest.fixture(scope="module")
def classifier():
    if not (MODEL / "model_quantized.onnx").is_file():
        if os.environ.get("ONYX_NLP_REQUIRE_MODEL"):
            pytest.fail("the model is required in this run")
        pytest.skip("build the model: python nlp/tools/build_model.py")
    return Classifier(MODEL)


def test_recognises_credential_dumping(classifier):
    text = "The actor used Mimikatz to dump credentials from LSASS memory. The meeting is on Tuesday afternoon."
    result = classifier.analyze(text, threshold=0.7)
    assert [t["id"] for t in result["techniques"]] == ["T1003.001"]
    assert result["sentences"] == 2


def test_similarity_ranks_the_related_report_first(classifier):
    base = "The group sent spearphishing emails carrying a malicious attachment."
    near = "Victims received targeted e-mails with weaponised documents attached."
    far = "The malware deletes its files to cover its tracks."
    assert classifier.similarity(base, near) > classifier.similarity(base, far)
