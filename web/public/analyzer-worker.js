// Runs the quantised SciBERT model with ONNX Runtime (WebAssembly), off the main thread.
// The report text never leaves the browser: only the model files are downloaded.
import * as ort from "./ort/ort.wasm.min.mjs";

const here = new URL("./", self.location.href);
let session = null;

async function load() {
  ort.env.wasm.numThreads = 1; // several threads would need cross-origin isolation headers
  ort.env.logLevel = "error"; // CPU detection warnings are not errors
  ort.env.wasm.wasmPaths = new URL("ort/", here).href;
  return ort.InferenceSession.create(new URL("model/model_quantized.onnx", here).href, { logSeverityLevel: 3 });
}

self.onmessage = async (event) => {
  const { id, tokens } = event.data ?? {};
  try {
    session = session ?? load();
    const model = await session;
    const tensor = (values) => new ort.Tensor("int64", BigInt64Array.from(values, BigInt), [1, values.length]);
    const output = await model.run(
      { input_ids: tensor(tokens), attention_mask: tensor(tokens.map(() => 1)), token_type_ids: tensor(tokens.map(() => 0)) },
      ["logits"],
    );
    self.postMessage({ id, logits: Array.from(output.logits.data) });
  } catch (err) {
    session = null;
    self.postMessage({ id, error: String(err && err.message ? err.message : err) });
  }
};
