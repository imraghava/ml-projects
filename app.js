// Story Spinner page: draws what the Ruby code (running in worker.js) returns. All the language modelling is in Ruby.
"use strict";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = (x, d = 0) => (x * 100).toFixed(d) + "%";
const PARA = "<p>";

let styles = [];
let results = null;
let story = null; // the latest chunk from Ruby
let seed = 1;
let spinning = false;
const worker = new Worker("worker.js");

function setStatus(text, cls = "") {
  $("status").textContent = text;
  $("status").className = cls;
}

// ---- tabs ----
const TABS = ["spin", "who", "how"];
function showTab(name) {
  for (const t of TABS) {
    $("tab-" + t).setAttribute("aria-selected", String(t === name));
    $("panel-" + t).hidden = t !== name;
  }
}
for (const t of TABS) $("tab-" + t).addEventListener("click", () => showTab(t));

// ---- controls ----
function styleName(id) {
  const s = styles.find((x) => x.id === id);
  return s ? s.name : id;
}

function fillStyles() {
  $("style").innerHTML = styles.map((s) => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
  refreshBlend();
}

function refreshBlend() {
  const st = $("style").value;
  const cur = $("blend").value;
  $("blend").innerHTML = '<option value="">nobody (one style)</option>' +
    styles.filter((s) => s.id !== st).map((s) => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
  if (cur && cur !== st) $("blend").value = cur;
  refreshMix();
}

function refreshMix() {
  const b = $("blend").value;
  $("mix-wrap").hidden = !b;
  const w = Number($("mix").value);
  $("mix-out").textContent = `${w}% ${styleName($("style").value)} / ${100 - w}% ${styleName(b)}`;
}

$("style").addEventListener("change", () => {
  const old = styles.find((s) => $("prompt").dataset.from === s.id);
  const s = styles.find((x) => x.id === $("style").value);
  if (!$("prompt").value.trim() || (old && $("prompt").value === old.opening)) {
    $("prompt").value = s.opening;
    $("prompt").dataset.from = s.id;
  }
  refreshBlend();
});
$("blend").addEventListener("change", refreshMix);
$("mix").addEventListener("input", refreshMix);
$("temp").addEventListener("input", () => { $("temp-out").textContent = Number($("temp").value).toFixed(1); });
$("spin").addEventListener("click", () => startSpin(seed));
$("again").addEventListener("click", () => startSpin(++seed));
$("prompt").addEventListener("keydown", (e) => { if (e.key === "Enter" && !$("spin").disabled) startSpin(seed); });

function startSpin(s) {
  spinning = true;
  $("why").hidden = true;
  $("spin-stats").textContent = "";
  $("story").innerHTML = '<p><span class="cursor"></span></p>';
  setStatus("Writing\u2026");
  worker.postMessage({
    type: "spin",
    args: {
      prompt: $("prompt").value, style: $("style").value, blend: $("blend").value,
      weight: $("blend").value ? Number($("mix").value) / 100 : 1, length: Number($("length").value),
      temperature: Number($("temp").value), seed: s,
    },
  });
}

// ---- drawing the story ----
function renderStory(data) {
  let html = "<p>";
  for (const [sep, w] of data.prompt) {
    if (w === PARA) { html += "</p><p>"; continue; }
    html += esc(sep) + `<span class="prompt">${esc(w)}</span>`;
  }
  data.tokens.forEach((t, i) => {
    if (t.w === PARA) { html += "</p><p>"; return; }
    const m = t.m >= 3 ? "m3" : t.m === 2 ? "m2" : t.m === 0 ? "m0" : "m1";
    html += esc(t.s) + `<span class="w ${m}" data-i="${i}" tabindex="0">${esc(t.w)}</span>`;
  });
  if (!data.done) html += '<span class="cursor"></span>';
  html += "</p>";
  $("story").innerHTML = html.replace(/<p><\/p>/g, "");
}

function contextBefore(i) {
  const words = story.prompt.map((p) => p[1]).concat(story.tokens.map((t) => t.w));
  const at = story.prompt.length + i;
  return words.slice(Math.max(0, at - 3), at).map((w) => (w === PARA ? "\u00b6" : w)).join(" ");
}

function showWhy(i) {
  const t = story.tokens[i];
  document.querySelectorAll(".page .w.sel").forEach((el) => el.classList.remove("sel"));
  const el = document.querySelector(`.page .w[data-i="${i}"]`);
  if (el) el.classList.add("sel");
  const ctx = contextBefore(i);
  const runs = ["The books never had this word right after the one before it: the model backed off to how common the word is.",
    "The books had this word after the word before it, but not after the two before.",
    "The last two words and this one appear together in the books.",
    "The last three words and this one appear together in the books."];
  const top = Math.max(...t.alts.map((a) => a[1]), 0.0001);
  const inTop = t.alts.some((a) => a[0] === t.w);
  const rows = t.alts.map(([w, q]) => `<div class="bar ${w === t.w ? "pick" : ""}"><span class="label">${esc(w === PARA ? "\u00b6 new paragraph" : w)}</span>` +
    `<span class="track"><span class="fill" style="width:${(q / top) * 100}%"></span></span><span class="num">${pct(q, 1)}</span></div>`).join("");
  $("why").innerHTML = `<h3>Why \u201c${esc(t.w)}\u201d?</h3>` +
    `<p class="ctx">After \u201c\u2026${esc(ctx)}\u201d the model's top choices (shares of its 40 best guesses):</p>${rows}` +
    (inTop ? "" : `<p class="muted">It picked \u201c${esc(t.w)}\u201d, its choice number ${t.r}: the wildness setting lets less likely words through.</p>`) +
    `<p class="muted">${runs[Math.min(t.m, 3)]}</p>`;
  $("why").hidden = false;
}

$("story").addEventListener("click", (e) => {
  const el = e.target.closest(".w");
  if (el && story) showWhy(Number(el.dataset.i));
});
$("story").addEventListener("keydown", (e) => {
  const el = e.target.closest(".w");
  if (el && story && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); showWhy(Number(el.dataset.i)); }
});

function finishStats(data) {
  const words = data.tokens.filter((t) => t.w !== PARA);
  const n = words.length;
  const m3 = words.filter((t) => t.m >= 3).length;
  const m0 = words.filter((t) => t.m === 0).length;
  $("spin-stats").textContent = `${n} new words in ${(data.ms / 1000).toFixed(1)} s (Ruby in your browser). ` +
    `${pct(m3 / n)} continue a 4-word run from the books; ${pct(m0 / n)} are pairings the books never had.`;
}

// ---- who wrote this ----
$("who-go").addEventListener("click", () => {
  $("who-out").dataset.expect = "";
  worker.postMessage({ type: "who", text: $("who-text").value });
});

function renderWho(d) {
  if (d.error) { $("who-out").innerHTML = `<p class="muted">${esc(d.error)}</p>`; return; }
  const expect = $("who-out").dataset.expect;
  const sorted = d.styles.slice().sort((a, b) => b.posterior - a.posterior);
  let verdict = `Most like <b>${esc(styleName(d.best))}</b>`;
  if (expect) verdict += expect === d.best ? ' <span class="right">\u2713 right</span>' : ` <span class="wrong">\u2717 it was ${esc(styleName(expect))}</span>`;
  const rows = sorted.map((s) => `<div class="bar ${s.id === d.best ? "pick" : ""}"><span class="label">${esc(styleName(s.id))}</span>` +
    `<span class="track"><span class="fill" style="width:${Math.max(s.posterior * 100, 0.5)}%"></span></span><span class="num">${pct(s.posterior, s.posterior > 0.995 || s.posterior < 0.005 ? 0 : 1)}</span></div>`).join("");
  const ppl = sorted.map((s) => `${esc(styleName(s.id))} ${s.perplexity.toFixed(0)}`).join(" \u00b7 ");
  $("who-out").innerHTML = `<p class="verdict">${verdict}</p>${rows}` +
    `<p class="muted">Chance of each style given the words (Bayes' rule, equal priors), from ${d.tokens} tokens` +
    (d.unknown ? `, ${d.unknown} of them outside the models' vocabulary` : "") + `. Perplexity (lower = more like that style): ${ppl}.</p>`;
}

function fillSamples() {
  if (!results) return;
  $("samples").innerHTML = results.samples.map((s, i) => `<button class="sample" data-i="${i}">Passage ${i + 1}</button>`).join(" ");
  $("samples").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const s = results.samples[Number(b.dataset.i)];
    $("who-text").value = s.text;
    $("who-out").dataset.expect = s.style;
    worker.postMessage({ type: "who", text: s.text });
  });
}

// ---- how it works ----
function renderHow() {
  if (!results) return;
  const R = results;
  const T = R.test.per_style;
  const names = Object.fromEntries(R.data.styles.map((s) => [s.id, s.name]));
  const ch = R.selection.chosen;
  const w100 = R.who_wrote["100"], w25 = R.who_wrote["25"];
  const C = R.copying;
  const fmt = (x) => Number(x).toLocaleString("en-US");
  let h = `<h2>The idea</h2>
  <p>A <b>Markov chain</b> writes the next word by looking only at the last few words. Count, in the books, which words came after each run of ${ch.order - 1} words, and you can roll a die weighted by those counts. That is a <b>${ch.order}-gram language model</b>: the same idea as your phone's next-word suggestions, and the great-grandparent of today's chatbots, which look at thousands of words instead of ${ch.order - 1}.</p>
  <p>Runs of words the books never had would get zero chance, so the model uses <b>Kneser-Ney smoothing</b>: it takes a little probability from every seen word and gives it to shorter contexts, down to "how many different words does this word follow". Everything (reading the books, counting, smoothing, sampling) is written from scratch in Ruby, and the same Ruby runs here in your browser with ruby.wasm.</p>
  <h2>The data</h2>
  <p>Ten public-domain books (Project Gutenberg, via the NLTK data corpus) in five styles. Each book is cut into 20 runs of paragraphs: 16 runs for training, 2 for the dev set (used to choose the model) and 2 for the test set (scored once). Whole runs are held out, so a test sentence never has its neighbours in training.</p>
  <table><tr><th>Style</th><th>Books</th><th>Training tokens</th><th>Test tokens</th></tr>` +
    R.data.styles.map((s) => `<tr><td>${esc(s.name)}</td><td>${esc(s.by || s.books.join(", "))}</td><td>${fmt(R.data.tokens[s.id].train)}</td><td>${fmt(R.data.tokens[s.id].test)}</td></tr>`).join("") + `</table>
  <h2>How well does it predict the next word? (held-out test)</h2>
  <p><b>Perplexity</b> is how many words the model is effectively choosing between at each step: lower is better. Order ${ch.order} with counts below ${ch.min_count} pruned was chosen on the dev set as the best that fits ${R.selection.size_budget_bytes / 1e6} MB, small enough to download.</p>
  <table><tr><th>Style</th><th>Word frequency only (unigram)</th><th>Textbook bigram (add-one)</th><th>This model</th></tr>` +
    Object.entries(T).map(([id, t]) => `<tr><td>${esc(names[id])}</td><td>${t.unigram}</td><td>${t.bigram_add_one}</td><td class="best">${t.model}</td></tr>`).join("") +
    `<tr><td><b>Mean</b></td><td>${R.test.mean.unigram}</td><td>${R.test.mean.bigram_add_one}</td><td class="best">${R.test.mean.model}</td></tr></table>
  <h2>Who wrote this? (held-out test passages)</h2>
  <table><tr><th>Passage</th><th>Passages</th><th>This model</th><th>Word counts only</th><th>Guessing</th></tr>
  <tr><td>100 tokens</td><td>${fmt(w100.passages)}</td><td class="best">${w100.model}%</td><td>${w100.unigram}%</td><td>${w100.chance}%</td></tr>
  <tr><td>25 tokens</td><td>${fmt(w25.passages)}</td><td class="best">${w25.model}%</td><td>${w25.unigram}%</td><td>${w25.chance}%</td></tr></table>
  <p class="muted">Mean accuracy over the five styles. Word counts alone already do well; word order adds a little.</p>
  <h2>Does it just copy the books?</h2>
  <p>In ${C.stories} stories per style, ${C.mean_generated}% of 8-word runs (at wildness ${C.temperature}) appear word for word in the training books, against ${C.mean_test_text}% for real held-out text by the same authors. So it does lift a few more stock phrases than a person would, and at wildness 1.0 the share drops to ${C.mean_generated_t1}%. With only ${ch.order - 1} words of memory it can't keep a plot: expect grammar that holds for a few words at a time, and dream logic beyond that.</p>
  <p><a href="https://github.com/imraghava/ml-projects/blob/main/19-story-spinner/reports/RESULTS.md">All the numbers</a> come from <code>train/train.rb</code>.</p>`;
  $("how").innerHTML = h;
}

// ---- worker messages ----
worker.onmessage = (e) => {
  const m = e.data;
  if (m.type === "status") setStatus(m.text);
  else if (m.type === "ready") {
    styles = m.info.styles;
    fillStyles();
    $("style").value = "fairy";
    $("prompt").value = styles.find((s) => s.id === "fairy").opening;
    $("prompt").dataset.from = "fairy";
    refreshBlend();
    for (const id of ["spin", "again", "who-go"]) $(id).disabled = false;
    setStatus(`Ready: Ruby ${m.ruby} is running in your browser, with ${m.info.vocab.toLocaleString("en-US")} words in its vocabulary.`, "ok");
    document.body.dataset.ready = "1";
  } else if (m.type === "chunk") {
    story = m.data;
    renderStory(story);
    if (story.done) {
      spinning = false;
      finishStats(story);
      setStatus("Done. Tap a word to see why the model picked it.", "ok");
      document.body.dataset.spun = String(Number(document.body.dataset.spun || 0) + 1);
    }
  } else if (m.type === "who") {
    renderWho(m.data);
    document.body.dataset.who = String(Number(document.body.dataset.who || 0) + 1);
  } else if (m.type === "error") {
    setStatus("Something went wrong: " + m.text, "err");
  }
};

fetch("results.json").then((r) => r.json()).then((r) => { results = r; renderHow(); fillSamples(); }).catch(() => {});
worker.postMessage({ type: "init" });

if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
  window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
}
