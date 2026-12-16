# SciBERT: technique suggestions from report text

## What it is

| Part | Method |
|---|---|
| Indicators (addresses, URLs, hashes, CVE ids) | Patterns and validity checks, `nlp/onyx_nlp/iocs.py` |
| ATT&CK techniques | SciBERT fine-tuned to 50 techniques, per sentence |
| Report similarity | Cosine of the mean-pooled 768-dimension SciBERT vectors |

**Credit.** The weights are the single-label model of the
[TRAM project](https://github.com/center-for-threat-informed-defense/tram) by
MITRE's Center for Threat-Informed Defense (Apache-2.0), built on
[SciBERT](https://github.com/allenai/scibert) by the Allen Institute for AI
(Apache-2.0). ONYX integrates, converts, quantises and evaluates it. ONYX did not train it.

The entity recognition here is rule-based. No NER model was trained.

## Pipeline

report → sentences → WordPiece tokens (max. 128) → SciBERT (ONNX, int8, 111 MB) →
softmax over 50 classes → keep sentences above the threshold → best sentence per technique.

The same split and rules run in the API and in the browser (Pyodide). The browser
tokenizer is checked against the Python one in `web/tests/unit/analyzer.test.ts`.

## Evaluation

Reproduce with `python nlp/tools/evaluate.py`; raw results in `nlp/evaluation.json`.

- Positives: ATT&CK procedure examples absent from the TRAM training file (48 of the
  50 techniques have some). Negatives: first sentence of ATT&CK group and campaign descriptions.
- The threshold is the lowest with at most 10 % false alarms on one half; results are from the other half (468 positives, 75 negatives).

| Measure | Result |
|---|---:|
| Correct technique first / in the first three | 82.7 % / 92.5 % |
| At threshold 0.95: precision / recall / false alarms | 94 % / 60 % / 5 % |
| Keyword matcher of the prototype: recall (parent technique) / false alarms | 19 % / 15 % |
| Nearest sentence has the same technique: SciBERT vectors / TF-IDF | 84 % / 43 % |

## Why a threshold matters

The model has no "none of these" class. At a threshold of 0.5 it flags about 40 % of
sentences that describe no technique. TRAM's multi-label model raises far fewer false
alarms but found the right technique first only 47 % of the time on the same positives
(that comparison is not part of `evaluate.py`).

## Limits

- ATT&CK procedure examples are short and clean, and close in style to training text.
  Expect lower numbers on real reports. The negatives are few and also from ATT&CK.
- 50 techniques, English only. A score is not a probability.
- `T1562.001` and `T1574.002` are retired in current ATT&CK; they are marked as such.
- Suggestions never change an indicator's confidence score and create no rule on their own.

## Run it

```bash
pip install -e "./nlp[build]"
python nlp/tools/build_model.py            # downloads about 440 MB, checks SHA-256
python -m onyx_nlp report.txt              # command line
ONYX_NLP_MODEL_DIR=nlp/model python -m onyx_api serve   # POST /api/nlp/analyze
(cd web && npm run build)                  # includes the model in the Analyzer page
```

## Questions to be ready for

1. Why SciBERT and not keywords? (the table above)
2. Why does a "Tuesday meeting" sentence get a technique at all? (no "none" class; the softmax must sum to 1)
3. Why is the threshold 0.95, and what does lowering it cost?
4. What does quantisation change? (four times smaller; on 936 sentences it agreed with the full model on 98 % of top choices)
5. What did you train? (Nothing here. Fine-tuning on your own labelled data would be the next step.)
