import { asset } from "./config";
import { runEngine } from "./engine";
import { encode, parseVocabulary, type Vocabulary } from "./wordpiece";

export type Technique = { id: string; name: string; retired?: boolean };
export type Suggestion = Technique & { score: number; sentence: string };
export type Indicator = { kind: string; value: string };
export const DEFAULT_THRESHOLD = 0.95;

/** Softmax over the logits: a relative score, not a calibrated probability. */
export function softmax(logits: number[]): number[] {
  const max = Math.max(...logits);
  const exp = logits.map((v) => Math.exp(v - max));
  const sum = exp.reduce((a, b) => a + b, 0);
  return exp.map((v) => v / sum);
}

/** For each technique above the threshold, keep its best supporting sentence. */
export function rank(rows: { sentence: string; logits: number[] }[], techniques: Technique[], threshold: number): Suggestion[] {
  const best = new Map<string, Suggestion>();
  for (const { sentence, logits } of rows) {
    const scores = softmax(logits);
    const top = scores.indexOf(Math.max(...scores));
    const technique = techniques[top];
    const score = scores[top] ?? 0;
    if (technique && score >= threshold && score > (best.get(technique.id)?.score ?? 0)) {
      best.set(technique.id, { ...technique, score, sentence });
    }
  }
  return [...best.values()].sort((a, b) => b.score - a.score);
}

let worker: Worker | null = null;
let nextId = 1;

function infer(tokens: number[]): Promise<number[]> {
  worker ??= new Worker(asset("analyzer-worker.js"), { type: "module" });
  const id = nextId++;
  const w = worker;
  return new Promise((resolve, reject) => {
    const onMessage = (event: MessageEvent<{ id: number; logits?: number[]; error?: string }>) => {
      if (event.data.id !== id) return;
      w.removeEventListener("message", onMessage);
      if (event.data.logits) resolve(event.data.logits);
      else reject(new Error(event.data.error ?? "inference failed"));
    };
    w.addEventListener("message", onMessage);
    w.postMessage({ id, tokens });
  });
}

let resources: Promise<{ vocabulary: Vocabulary; techniques: Technique[] }> | null = null;

async function text(path: string): Promise<string> {
  const response = await fetch(asset(path));
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.text();
}

/** True when this deployment ships the model files (about 111 MB). */
export async function modelAvailable(): Promise<boolean> {
  try {
    // Written by prepare-assets in every build, so a build without the model causes no 404.
    return (JSON.parse(await text("model/status.json")) as { available: boolean }).available;
  } catch {
    return false;
  }
}

export async function analyze(report: string, threshold: number, onProgress: (done: number, total: number) => void) {
  resources ??= Promise.all([text("model/vocab.txt"), text("model/techniques.json")]).then(([v, t]) => ({
    vocabulary: parseVocabulary(v),
    techniques: JSON.parse(t) as Technique[],
  }));
  const { vocabulary, techniques } = await resources;
  // Indicators and sentence splitting come from the same Python modules as the API.
  const prepared = await runEngine<{ indicators: Indicator[]; sentences: string[] }>({ op: "report", text: report });
  if (!prepared.ok) throw new Error(prepared.error);
  const rows: { sentence: string; logits: number[] }[] = [];
  for (const [index, sentence] of prepared.result.sentences.entries()) {
    rows.push({ sentence, logits: await infer(encode(sentence, vocabulary)) });
    onProgress(index + 1, prepared.result.sentences.length);
  }
  return { indicators: prepared.result.indicators, sentences: rows.length, techniques: rank(rows, techniques, threshold) };
}
