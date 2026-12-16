"""``python -m onyx_nlp --model <dir> report.txt [--compare other.txt]``"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .classifier import DEFAULT_THRESHOLD, Classifier


def main() -> None:
    parser = argparse.ArgumentParser(prog="onyx_nlp", description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--model", type=Path, default=Path("nlp/model"))
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--compare", type=Path, help="second report: print the cosine similarity")
    args = parser.parse_args()
    classifier = Classifier(args.model)
    text = args.report.read_text("utf-8")
    result = classifier.analyze(text, args.threshold)
    if args.compare:
        result["similarity"] = round(classifier.similarity(text, args.compare.read_text("utf-8")), 4)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
