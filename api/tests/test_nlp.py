import pytest

from onyx_api.routers import nlp


def test_analysis_is_disabled_without_a_model(client, monkeypatch):
    monkeypatch.delenv("ONYX_NLP_MODEL_DIR", raising=False)
    response = client.post("/api/nlp/analyze", json={"text": "Some report text here."})
    assert response.status_code == 503
    assert "docs/scibert.md" in response.json()["detail"]


def test_a_broken_model_directory_is_not_leaked(client, monkeypatch, tmp_path):
    monkeypatch.setenv("ONYX_NLP_MODEL_DIR", str(tmp_path / "secret-path"))
    response = client.post("/api/nlp/analyze", json={"text": "Some report text here."})
    assert response.status_code == 503
    assert "secret-path" not in response.text


def test_analysis_passes_the_threshold_to_the_classifier(client, monkeypatch):
    class Fake:
        def analyze(self, text, threshold):
            return {"text": text, "threshold": threshold}

    monkeypatch.setattr(nlp, "get_classifier", lambda: Fake())
    response = client.post("/api/nlp/analyze", json={"text": "abc", "threshold": 0.9})
    assert response.json() == {"text": "abc", "threshold": 0.9}


@pytest.mark.parametrize(
    "body", [{}, {"text": ""}, {"text": "x" * 20_001}, {"text": "a", "threshold": 0.1}, {"text": "a", "extra": 1}]
)
def test_bad_input_is_refused(client, body):
    assert client.post("/api/nlp/analyze", json=body).status_code == 422
