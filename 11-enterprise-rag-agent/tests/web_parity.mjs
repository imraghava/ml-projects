// Runs the browser engine under Node for tests/test_web_parity.py.
// usage: node web_parity.mjs <index.json> <questions.json> [<embeddings.f32> <query_vecs.json>]
import { readFileSync } from "node:fs";
import { Engine } from "../web/engine.js";

const [indexPath, questionsPath, embPath, qvecPath] = process.argv.slice(2);
const index = JSON.parse(readFileSync(indexPath, "utf8"));
const questions = JSON.parse(readFileSync(questionsPath, "utf8"));
let emb = null;
let qvecs = null;
if (embPath) {
  const buf = readFileSync(embPath);
  emb = new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4);
  qvecs = JSON.parse(readFileSync(qvecPath, "utf8"));
}
const engine = new Engine(index, emb);
const out = questions.map((q, i) => {
  const bm = engine.answer(q);
  const row = { bm25_ids: bm.sources.map((s) => s.chunk.id), coverage: bm.coverage, refused: bm.refused, text: bm.text };
  if (qvecs) {
    const hy = engine.search(q, { queryVec: qvecs[i] });
    row.hybrid_ids = hy.hits.map((h) => h.chunk.id);
  }
  return row;
});
process.stdout.write(JSON.stringify(out));
