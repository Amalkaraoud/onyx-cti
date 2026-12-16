"""Evaluate the quantised model on text that is not in its training set.

    python nlp/tools/evaluate.py --model nlp/model

Test sentences: MITRE ATT&CK "procedure examples" for the 50 techniques, minus any
sentence found in the TRAM training file. Negative sentences: the first sentence of
ATT&CK group and campaign descriptions, which describe an actor, not a technique.
The threshold is chosen on one half and every number is reported on the other half.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import urllib.request
from pathlib import Path

import numpy as np
from keyword_baseline import match

from onyx_nlp.classifier import TECHNIQUES, Classifier

# Pinned releases, so that the numbers can be reproduced.
ATTACK = "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/a8db2f52eb933c9c99060c123e088b3326d3a607/enterprise-attack/enterprise-attack.json"
TRAM = "https://raw.githubusercontent.com/center-for-threat-informed-defense/tram/f29793d8d665f7f552898696e00065ef24a29a20/data/tram2-data/single_label.json"


def load(url: str, path: Path):
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, path)
    return json.loads(path.read_text("utf-8"))


def clean(text: str) -> str:
    text = re.sub(r"\(Citation:[^)]*\)", "", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text))
    return text.strip().split("\n")[0]


def datasets(cache: Path) -> tuple[list[tuple[str, str]], list[str]]:
    objects = load(ATTACK, cache / "attack.json")["objects"]
    trained = "\n".join(row["text"].lower() for row in load(TRAM, cache / "tram_single_label.json"))
    wanted = {t["id"] for t in TECHNIQUES}
    ids = {o["id"]: o["external_references"][0]["external_id"] for o in objects if o["type"] == "attack-pattern"}
    examples: dict[str, set[str]] = {}
    actors = set()
    for o in objects:
        if o.get("revoked") or not o.get("description"):
            continue
        if o["type"] == "relationship" and o["relationship_type"] == "uses" and ids.get(o["target_ref"]) in wanted:
            sentence = clean(o["description"])
            if 30 < len(sentence) < 500 and sentence.lower() not in trained:
                examples.setdefault(ids[o["target_ref"]], set()).add(sentence)
        elif o["type"] in ("intrusion-set", "campaign"):
            actors.add(clean(o["description"]).split(". ")[0].rstrip(".") + ".")
    rng = random.Random(7)
    positives = [(s, t) for t in sorted(examples) for s in rng.sample(sorted(examples[t]), min(20, len(examples[t])))]
    negatives = rng.sample(sorted(actors), min(150, len(actors)))
    rng.shuffle(positives)
    return positives, negatives


def tfidf(texts: list[str]) -> np.ndarray:
    documents = [re.findall(r"[a-z0-9]+", t.lower()) for t in texts]
    vocabulary = {w: i for i, w in enumerate(sorted({w for d in documents for w in d}))}
    matrix = np.zeros((len(texts), len(vocabulary)), dtype=np.float32)
    for row, words in enumerate(documents):
        for word in words:
            matrix[row, vocabulary[word]] += 1
    matrix *= np.log(len(texts) / (matrix > 0).sum(0))
    return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


def nearest_same_label(vectors: np.ndarray, labels: list[str]) -> float:
    similarity = vectors @ vectors.T
    np.fill_diagonal(similarity, -np.inf)
    return float(np.mean([labels[i] == labels[j] for i, j in enumerate(similarity.argmax(1))]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("nlp/model"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/onyx-nlp"))
    parser.add_argument("--out", type=Path, default=Path("nlp/evaluation.json"))
    args = parser.parse_args()
    positives, negatives = datasets(args.cache)
    classifier = Classifier(args.model)

    def scored(sentences: list[str]):
        return [classifier.predict(s, top=3) for s in sentences]

    predictions, background = scored([s for s, _ in positives]), scored(negatives)

    def measure(rows: range, neg_rows: range, threshold: float) -> dict[str, float]:
        hits = [(predictions[i][0]["score"] >= threshold, predictions[i][0]["id"] == positives[i][1]) for i in rows]
        answered = [correct for said, correct in hits if said]
        return {
            "threshold": threshold,
            "precision": round(float(np.mean(answered)), 4) if answered else 0.0,
            "recall": round(sum(answered) / len(hits), 4),
            "false_alarm_rate": round(float(np.mean([background[i][0]["score"] >= threshold for i in neg_rows])), 4),
        }

    half, neg_half = len(positives) // 2, len(negatives) // 2
    tune, held = range(half), range(half, len(positives))
    candidates = [measure(tune, range(neg_half), t) for t in (0.5, 0.7, 0.9, 0.95, 0.98)]
    usable = [c for c in candidates if c["false_alarm_rate"] <= 0.10] or candidates[-1:]
    chosen = usable[0]["threshold"]  # the lowest threshold with at most 10 % false alarms
    keyword = [match(positives[i][0]) for i in held]
    keyword_hits = [
        positives[i][1].split(".")[0] in {k.split(".")[0] for k in found} for i, found in zip(held, keyword)
    ]
    held_texts, held_labels = [positives[i][0] for i in held], [positives[i][1] for i in held]
    report = {
        "test_sentences": len(held),
        "negative_sentences": len(negatives) - neg_half,
        "techniques_with_examples": len({t for _, t in positives}),
        "scibert_top1": round(float(np.mean([predictions[i][0]["id"] == positives[i][1] for i in held])), 4),
        "scibert_top3": round(float(np.mean([positives[i][1] in [p["id"] for p in predictions[i]] for i in held])), 4),
        "at_threshold": measure(held, range(neg_half, len(negatives)), chosen),
        "tuning_half": candidates,
        "keyword_baseline_parent_recall": round(float(np.mean(keyword_hits)), 4),
        "keyword_baseline_false_alarm_rate": round(float(np.mean([bool(match(n)) for n in negatives[neg_half:]])), 4),
        "similarity_nearest_same_technique": {
            "scibert_embedding": round(
                nearest_same_label(np.stack([classifier.embed(t) for t in held_texts]), held_labels), 4
            ),
            "tfidf_baseline": round(nearest_same_label(tfidf(held_texts), held_labels), 4),
        },
    }
    args.out.write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
