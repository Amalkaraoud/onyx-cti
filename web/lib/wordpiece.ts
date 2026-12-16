// BERT "uncased" tokenisation, as used to train the SciBERT model.
// tests/unit/wordpiece.test.ts compares it with the Python tokenizer's output.

export type Vocabulary = Map<string, number>;

export function parseVocabulary(text: string): Vocabulary {
  return new Map(text.split(/\r?\n/).filter(Boolean).map((token, id) => [token, id]));
}

// BERT treats every ASCII symbol as punctuation, plus the Unicode punctuation class.
const PUNCTUATION = /([!-/:-@[-`{-~\p{P}])/u;
const CJK = /([\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff])/g;

export function basicTokens(text: string): string[] {
  const clean = text
    .replace(/[\t\n\r]/g, " ")
    .replace(/[\u0000\ufffd\p{Cc}\p{Cf}]/gu, "")
    .replace(CJK, " $1 ");
  return clean
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{Mn}/gu, "")
    .split(/[\s\p{Zs}]+/u)
    .flatMap((word) => word.split(PUNCTUATION))
    .filter(Boolean);
}

/** Greedy longest-match split of one word into sub-words. */
function subwords(word: string, vocabulary: Vocabulary): string[] {
  const chars = Array.from(word);
  if (chars.length > 100) return ["[UNK]"];
  const pieces: string[] = [];
  let start = 0;
  while (start < chars.length) {
    let end = chars.length;
    let piece = "";
    while (start < end) {
      const candidate = (start > 0 ? "##" : "") + chars.slice(start, end).join("");
      if (vocabulary.has(candidate)) {
        piece = candidate;
        break;
      }
      end -= 1;
    }
    if (!piece) return ["[UNK]"];
    pieces.push(piece);
    start = end;
  }
  return pieces;
}

export function encode(text: string, vocabulary: Vocabulary, maxTokens = 128): number[] {
  const id = (token: string) => vocabulary.get(token) ?? 0;
  const body = basicTokens(text).flatMap((word) => subwords(word, vocabulary)).slice(0, maxTokens - 2);
  return [id("[CLS]"), ...body.map(id), id("[SEP]")];
}
