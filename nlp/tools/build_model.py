"""Download the pinned TRAM SciBERT weights and build the quantised ONNX model.

    pip install -e "./nlp[build]"
    python nlp/tools/build_model.py --out nlp/model

Every download is checked against a SHA-256 recorded here. Nothing downloaded is
executed: the PyTorch file is loaded with ``weights_only=True``.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import urllib.request
from pathlib import Path

TRAM = "https://ctidtram.blob.core.windows.net/tram-models/single-label-202308303"
SCIBERT = "https://huggingface.co/allenai/scibert_scivocab_uncased/resolve/main"
FILES = {
    "config.json": (f"{TRAM}/config.json", "52c38862e0f764635bde40a00e285ebb943ab8853d972d8c371212293fb2d4cd"),
    "pytorch_model.bin": (
        f"{TRAM}/pytorch_model.bin",
        "0aa519ba826d4c34d368f7a059732f8c0c35919c2eb385bda59fbecc36e3eb72",
    ),
    "vocab.txt": (f"{SCIBERT}/vocab.txt", "f0a650346e51ede8996710f79ba65d83fdb8da05b159f17037b74ba4e3a36c6f"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(cache: Path) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in FILES.items():
        target = cache / name
        if not target.is_file() or sha256(target) != expected:
            print(f"downloading {url}")
            urllib.request.urlretrieve(url, target)
        if sha256(target) != expected:
            raise SystemExit(f"checksum mismatch for {name}: refusing to build")


def export(cache: Path, out: Path) -> None:
    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic
    from transformers import BertForSequenceClassification, BertTokenizer

    model = BertForSequenceClassification.from_pretrained(cache, weights_only=True).eval()

    class WithEmbedding(torch.nn.Module):
        """Logits for classification and the mean-pooled hidden state for similarity."""

        def __init__(self) -> None:
            super().__init__()
            self.model = model

        def forward(self, input_ids, attention_mask, token_type_ids):
            encoded = self.model.bert(input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids)
            logits = self.model.classifier(encoded.pooler_output)
            mask = attention_mask.unsqueeze(-1).float()
            embedding = (encoded.last_hidden_state * mask).sum(1) / mask.sum(1)
            return logits, embedding

    out.mkdir(parents=True, exist_ok=True)
    tokenizer = BertTokenizer(str(cache / "vocab.txt"), do_lower_case=True)
    tokenizer.save_pretrained(out)
    sample = tokenizer("The actor dumped LSASS memory.", return_tensors="pt")
    names = ["input_ids", "attention_mask", "token_type_ids"]
    axes = {name: {0: "batch", 1: "sequence"} for name in names}
    axes |= {"logits": {0: "batch"}, "embedding": {0: "batch"}}
    full = out / "model.onnx"
    torch.onnx.export(
        WithEmbedding().eval(),
        tuple(sample[n] for n in names),
        str(full),
        input_names=names,
        output_names=["logits", "embedding"],
        dynamic_axes=axes,
        opset_version=17,
        dynamo=False,
    )
    quantize_dynamic(full, out / "model_quantized.onnx", weight_type=QuantType.QInt8)
    full.unlink()
    shutil.copy(cache / "vocab.txt", out / "vocab.txt")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("nlp/model"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/onyx-nlp"))
    args = parser.parse_args()
    fetch(args.cache)
    export(args.cache, args.out)
    print(f"model ready in {args.out}")


if __name__ == "__main__":
    main()
