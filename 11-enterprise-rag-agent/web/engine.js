// Browser edition of the RAG engine. A line-for-line port of the Python package
// (retrieval.py + agent.py): BM25, query coverage, reciprocal rank fusion and
// extractive cited answers. tests/test_web_parity.py checks both give the same results.

export const REFUSAL = "I couldn't find this in the documentation.";

const TOKEN = /[a-z0-9_]+/g;

export function makeTokenizer(stopwords) {
  const stop = new Set(stopwords);
  return function tokenize(text) {
    const out = [];
    for (const tok of text.toLowerCase().match(TOKEN) || []) {
      if (stop.has(tok) || tok.length < 2) continue;
      out.push(tok);
      if (tok.includes("_")) {
        for (const p of tok.split("_")) if (p.length > 1 && !stop.has(p)) out.push(p);
      }
    }
    return out;
  };
}

export function header(c) {
  return c.section ? `${c.title} › ${c.section}` : c.title;
}

function forIndex(c) {
  return `${header(c)}\n${c.text}`;
}

function topK(scores, k, keep = () => true) {
  const idx = [];
  for (let i = 0; i < scores.length; i++) if (keep(i)) idx.push(i);
  idx.sort((a, b) => scores[b] - scores[a] || a - b);
  return idx.slice(0, k);
}

export class Engine {
  constructor(index, embeddings = null) {
    this.cfg = index.config;
    this.chunks = index.chunks;
    this.tokenize = makeTokenizer(index.stopwords);
    this.embeddings = embeddings; // Float32Array, row-major [n_chunks x dim], L2-normalised
    this.docTerms = [];
    const df = new Map();
    const lengths = new Float64Array(this.chunks.length);
    const tfs = this.chunks.map((c, i) => {
      const tf = new Map();
      for (const t of this.tokenize(forIndex(c))) tf.set(t, (tf.get(t) || 0) + 1);
      let len = 0;
      for (const [t, n] of tf) {
        df.set(t, (df.get(t) || 0) + 1);
        len += n;
      }
      lengths[i] = len;
      this.docTerms.push(new Set(tf.keys()));
      return tf;
    });
    const n = this.chunks.length;
    const avg = lengths.reduce((a, b) => a + b, 0) / n;
    this.idf = new Map();
    for (const [t, d] of df) this.idf.set(t, Math.log(1 + (n - d + 0.5) / (d + 0.5)));
    this.maxIdf = Math.max(...this.idf.values());
    // Inverted index of precomputed BM25 term weights.
    const { k1, b } = this.cfg;
    this.postings = new Map();
    tfs.forEach((tf, i) => {
      const norm = k1 * (1 - b + (b * lengths[i]) / avg);
      for (const [t, f] of tf) {
        if (!this.postings.has(t)) this.postings.set(t, []);
        this.postings.get(t).push([i, (f * (k1 + 1)) / (f + norm)]);
      }
    });
  }

  get hasDense() {
    return this.embeddings !== null;
  }

  bm25(query) {
    const scores = new Float64Array(this.chunks.length);
    for (const t of new Set(this.tokenize(query))) {
      const idf = this.idf.get(t);
      if (idf === undefined) continue;
      for (const [i, w] of this.postings.get(t)) scores[i] += idf * w;
    }
    return scores;
  }

  dense(queryVec) {
    const dim = queryVec.length;
    const sims = new Float64Array(this.chunks.length);
    for (let i = 0; i < sims.length; i++) {
      let s = 0;
      const off = i * dim;
      for (let j = 0; j < dim; j++) s += this.embeddings[off + j] * queryVec[j];
      sims[i] = s;
    }
    return sims;
  }

  /** Hybrid when a query vector is supplied and embeddings are loaded, BM25 otherwise. */
  search(query, { k = this.cfg.k, queryVec = null } = {}) {
    const { pool, rrf_k: rrfK } = this.cfg;
    const bm = this.bm25(query);
    const bmIds = topK(bm, pool, (i) => bm[i] > 0);
    let order, score;
    let mode = "bm25";
    if (queryVec && this.hasDense) {
      mode = "hybrid";
      const sims = this.dense(queryVec);
      const dIds = topK(sims, pool);
      const fused = new Map();
      for (const ids of [bmIds, dIds]) {
        ids.forEach((i, r) => fused.set(i, (fused.get(i) || 0) + 1 / (rrfK + r + 1)));
      }
      // Stable sort keeps insertion order on ties, exactly like Python's sorted(reverse=True).
      order = [...fused.keys()].sort((a, b) => fused.get(b) - fused.get(a));
      score = (i) => fused.get(i);
    } else {
      order = bmIds;
      score = (i) => bm[i];
    }
    const hits = order.slice(0, k).map((i) => ({ chunk: this.chunks[i], index: i, score: score(i) }));
    return { hits, mode, coverage: this.coverage(query, hits.slice(0, 3)) };
  }

  /** IDF-weighted share of the question's terms that appear in the top results (see retrieval.py). */
  coverage(query, hits) {
    const terms = new Set(this.tokenize(query));
    if (!terms.size || !hits.length) return 0;
    let seen = 0;
    let total = 0;
    for (const t of terms) {
      const w = this.idf.get(t) ?? this.maxIdf;
      total += w;
      if (hits.some((h) => this.docTerms[h.index].has(t))) seen += w;
    }
    return seen / total;
  }

  answer(question, opts = {}) {
    const t0 = performance.now();
    const res = this.search(question, opts);
    const sources = res.hits.map((h, n) => ({ number: n + 1, chunk: h.chunk, score: h.score }));
    const base = { coverage: res.coverage, mode: res.mode, sources };
    if (res.coverage < this.cfg.min_coverage) {
      return { ...base, refused: true, text: REFUSAL, cited: [], ms: performance.now() - t0 };
    }
    const out = this.extractive(question, sources);
    return { ...base, ...out, ms: performance.now() - t0 };
  }

  extractive(question, sources) {
    const qTerms = new Set(this.tokenize(question));
    const candidates = [];
    for (const src of sources.slice(0, 3)) {
      const prose = src.chunk.text.replace(/```[\s\S]*?```/g, " ");
      for (let sent of prose.split(/(?<=[.!?])\s+|\n+/)) {
        sent = sent.replace(/^[ *-]+|[ *-]+$/g, ""); // Python: sent.strip(" *-")
        const terms = new Set(this.tokenize(sent));
        if (sent.split(/\s+/).filter(Boolean).length < 6 || !terms.size) continue;
        let overlap = 0;
        for (const t of qTerms) if (terms.has(t) && this.idf.has(t)) overlap += this.idf.get(t);
        candidates.push([overlap / Math.sqrt(terms.size) + 0.15 * (4 - src.number), src.number, sent]);
      }
    }
    candidates.sort((a, b) => b[0] - a[0] || b[1] - a[1] || (b[2] > a[2] ? 1 : b[2] < a[2] ? -1 : 0));
    const picked = candidates.slice(0, 3);
    if (!picked.length) return { refused: true, text: REFUSAL, cited: [] };
    const cited = new Set(picked.map((p) => p[1]));
    const lines = picked.map(([, n, s]) => `- ${s} [${n}]`);
    const code = /```python\n([\s\S]*?)```/.exec(sources[0].chunk.text);
    if (code && code[1].split("\n").length - 1 <= 18) {
      lines.push(`\nExample from the docs [1]:\n\`\`\`python\n${code[1].trimEnd()}\n\`\`\``);
      cited.add(1);
    }
    return {
      refused: false,
      text: "Here is what the documentation says:\n\n" + lines.join("\n"),
      cited: [...cited].sort((a, b) => a - b),
    };
  }
}
