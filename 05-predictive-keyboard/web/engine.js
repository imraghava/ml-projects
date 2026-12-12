// Browser suggestion engine: the same backoff lookup as src/keyboard/suggest.py
// (trigram context → bigram context → top words → any word by frequency, filtered by prefix).
// tests/test_parity.py checks it returns exactly what Python returns.

export const TOKEN = /[a-z0-9]+(?:[_'][a-z0-9]+)*/g;
const BOS = "<s>", UNK = "<unk>";

export class Keyboard {
  constructor(model) {
    this.vocab = model.vocab;
    this.known = new Set(model.vocab);
    this.tri = model.tri;
    this.bi = model.bi;
    this.uni = model.uni;
    this.all = model.vocab.map((_, i) => i);
  }

  suggest(context, prefix = "", k = 3) {
    let ctx = context.slice(-2).map((w) => (this.known.has(w) ? w : UNK));
    while (ctx.length < 2) ctx = [BOS, ...ctx];
    const lists = [this.tri[`${ctx[0]} ${ctx[1]}`] || [], this.bi[ctx[1]] || [], this.uni, prefix ? this.all : []];
    const out = [];
    for (const lst of lists) {
      for (const i of lst) {
        const w = this.vocab[i];
        if (w.startsWith(prefix) && !out.includes(w)) {
          out.push(w);
          if (out.length === k) return out;
        }
      }
    }
    return out;
  }

  /** Split the text before the cursor into (context words of the current sentence, partial word). */
  static parse(text) {
    const sentence = text.split(/[.!?]\s/).pop().toLowerCase();
    const words = sentence.match(TOKEN) || [];
    const endsInWord = /[a-z0-9_']$/i.test(sentence);
    const prefix = endsInWord && words.length ? words.pop() : "";
    return { words, prefix };
  }
}
