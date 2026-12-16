import { describe, expect, it } from "vitest";
import { rank, softmax } from "@/lib/analyzer";
import { encode, parseVocabulary } from "@/lib/wordpiece";
import cases from "../fixtures/tokenizer-cases.json";
import vocabulary from "../fixtures/tokenizer-vocab.json";

describe("WordPiece", () => {
  const vocab = new Map(Object.entries(vocabulary as Record<string, number>));

  it.each(cases)("matches the Python tokenizer: $text", ({ text, ids }) => {
    expect(encode(text, vocab)).toEqual(ids);
  });

  it("numbers vocabulary lines from zero", () => {
    expect(parseVocabulary("a\nb\n").get("b")).toBe(1);
  });
});

describe("ranking", () => {
  const techniques = [{ id: "T1", name: "one" }, { id: "T2", name: "two" }];

  it("turns logits into scores that sum to one", () => {
    expect(softmax([1000, 1000])).toEqual([0.5, 0.5]);
  });

  it("keeps the best sentence per technique and drops weak ones", () => {
    const rows = [
      { sentence: "weak", logits: [0.1, 0] },
      { sentence: "good", logits: [6, 0] },
      { sentence: "best", logits: [9, 0] },
    ];
    expect(rank(rows, techniques, 0.95).map((s) => [s.id, s.sentence])).toEqual([["T1", "best"]]);
  });
});
