// The ML.NET model, run in the browser (and in Node for the parity test). Features.cs and the exported trees
// (models/model.json, written by the C# trainer) are reproduced here step by step in 32-bit floats, like ML.NET.
(function (root) {
  'use strict';
  const f32 = Math.fround;
  const HIST = 256, COUNT = 274;

  function features(block) {
    const n = block.length;
    const f = new Float32Array(COUNT);
    if (n === 0) return f;
    const hist = new Int32Array(256);
    let sum = 0, run = 1, longest = 1, ff00 = 0, newline = 0, markup = 0, punct = 0, digits = 0, space = 0, evenZero = 0, oddZero = 0, absDiff = 0;
    const bigrams = new Map();
    for (let i = 0; i < n; i++) {
      const b = block[i];
      hist[b]++;
      sum += b;
      if (b === 10) newline++;
      if (b === 60 || b === 62 || b === 47 || b === 61) markup++;
      if (b === 123 || b === 125 || b === 34 || b === 58 || b === 91 || b === 93 || b === 44) punct++;
      if (b >= 48 && b <= 57) digits++;
      if (b === 32) space++;
      if (b === 0) { if (i % 2 === 0) evenZero++; else oddZero++; }
      if (i > 0) {
        const p = block[i - 1];
        absDiff += Math.abs(b - p);
        if (p === 0xFF && b === 0x00) ff00++;
        if (b === p) { run++; if (run > longest) longest = run; } else run = 1;
        const key = (p << 8) | b;
        bigrams.set(key, (bigrams.get(key) || 0) + 1);
      }
    }
    const mean = sum / n;
    let variance = 0, entropy = 0, distinct = 0, printable = 0, high = 0;
    for (let v = 0; v < 256; v++) {
      const c = hist[v];
      f[v] = c / n;
      if (c === 0) continue;
      distinct++;
      const p = c / n;
      entropy -= p * Math.log2(p);
      variance += c * (v - mean) * (v - mean);
      if ((v >= 32 && v < 127) || v === 9 || v === 10 || v === 13) printable += c;
      if (v >= 128) high += c;
    }
    let bigramEntropy = 0;
    for (const c of bigrams.values()) { const p = c / (n - 1); bigramEntropy -= p * Math.log2(p); }
    let k = HIST;
    f[k++] = entropy / 8;
    f[k++] = mean / 255;
    f[k++] = Math.sqrt(variance / n) / 128;
    f[k++] = f32(printable) / n;
    f[k++] = f32(hist[0]) / n;
    f[k++] = f32(high) / n;
    f[k++] = f32(distinct / 256);
    f[k++] = f32(longest) / n;
    f[k++] = n > 1 ? absDiff / (n - 1) / 255 : 0;
    f[k++] = f32(ff00 / 16);
    f[k++] = bigramEntropy / 16;
    f[k++] = f32(newline) / n;
    f[k++] = f32(markup) / n;
    f[k++] = f32(punct) / n;
    f[k++] = f32(digits) / n;
    f[k++] = f32(space) / n;
    f[k++] = f32(f32(evenZero) / n) * 2;
    f[k++] = f32(f32(oddZero) / n) * 2;
    return f;
  }

  function entropyBits(block) { return features(block)[HIST] * 8; }

  function treeOutput(t, x) {
    if (!t.left.length) return t.leaf[0];
    let node = 0;
    while (node >= 0) node = x[t.feature[node]] <= t.threshold[node] ? t.left[node] : t.right[node];
    return t.leaf[~node];
  }

  function predict(model, block) {
    const raw = features(block);
    const x = new Float32Array(raw.length);
    for (let i = 0; i < raw.length; i++) x[i] = f32(f32(raw[i] - model.offset[i]) * model.scale[i]);
    const probs = model.models.map((m) => {
      let s = m.bias;
      for (const t of m.trees) s += t.weight * treeOutput(t, x);
      return 1 / (1 + Math.exp(m.platt_slope * f32(s) + m.platt_offset));
    });
    const total = probs.reduce((a, b) => a + Math.max(0, b), 0);
    const ranked = model.classes.map((c, i) => ({ type: c, p: total > 0 ? Math.max(0, probs[i]) / total : 1 / probs.length }))
      .sort((a, b) => b.p - a.p || (a.type < b.type ? -1 : 1));
    return { type: ranked[0].type, confidence: ranked[0].p, top: ranked.slice(0, 3) };
  }

  function magic(b) {
    const starts = (arr) => arr.every((v, i) => b[i] === v);
    const text = (s) => starts([...s].map((c) => c.charCodeAt(0)));
    if (starts([0xFF, 0xD8, 0xFF])) return 'jpg';
    if (starts([0x89, 0x50, 0x4E, 0x47])) return 'png';
    if (text('GIF8')) return 'gif';
    if (text('BM')) return 'bmp';
    if (text('%PDF')) return 'pdf';
    if (starts([0x50, 0x4B, 0x03, 0x04])) return 'zip';
    if (starts([0x1F, 0x8B])) return 'gz';
    if (text('RIFF')) return 'wav';
    if (starts([0x7F, 0x45, 0x4C, 0x46])) return 'elf';
    if (text('<?xml')) return 'xml';
    if (text('<!DOCTYPE html') || text('<html')) return 'html';
    if (text('{') || text('[')) return 'json';
    return 'unknown';
  }

  const api = { features, entropyBits, predict, magic, BLOCK: 512 };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.FragmentModel = api;
})(typeof self !== 'undefined' ? self : this);
