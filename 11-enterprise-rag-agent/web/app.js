import { Engine, header } from "./engine.js";

const TRANSFORMERS_CDN = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const EXAMPLES = [
  "How do I return a 404 error when an item doesn't exist?",
  "How do I load an ML model once at startup and release it on shutdown?",
  "My React app runs on another domain. How do I let it call the API?",
  "How do I protect an endpoint with OAuth2 scopes?",
  "What is the capital of France?",
];

const $ = (id) => document.getElementById(id);
let engine = null;
let embed = null; // async (text) => Float32Array, once the neural model is ready

function setStatus(text, ok = false) {
  $("status").textContent = text;
  $("status").classList.toggle("ok", ok);
}

const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function inline(s) {
  return escapeHtml(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\[(\d+)\]/g, '<a class="cite" href="#src-$1">$1</a>');
}

function renderMarkdown(md) {
  const parts = md.split(/```(?:python)?\n([\s\S]*?)```/);
  let html = "";
  parts.forEach((part, i) => {
    if (i % 2 === 1) {
      html += `<pre><code>${escapeHtml(part.trimEnd())}</code></pre>`;
      return;
    }
    let list = [];
    const flush = () => {
      if (list.length) html += `<ul>${list.map((l) => `<li>${inline(l)}</li>`).join("")}</ul>`;
      list = [];
    };
    for (const line of part.split("\n")) {
      if (line.startsWith("- ")) list.push(line.slice(2));
      else {
        flush();
        if (line.trim()) html += `<p>${inline(line)}</p>`;
      }
    }
    flush();
  });
  return html;
}

function renderSources(ans) {
  if (ans.refused) {
    $("sources").innerHTML = '<p class="empty">No sources: the question is outside the documentation.</p>';
    return;
  }
  const cited = new Set(ans.cited);
  $("sources").innerHTML = ans.sources
    .map((s) => `<div class="src${cited.has(s.number) ? " cited" : ""}" id="src-${s.number}">
        <span class="num">[${s.number}]</span><a href="${escapeHtml(s.chunk.url)}" target="_blank" rel="noopener">${escapeHtml(header(s.chunk))}</a>
        <div class="url">${escapeHtml(s.chunk.url.replace(/^https?:\/\//, ""))}</div></div>`)
    .join("");
}

async function ask(question) {
  question = question.trim();
  if (!question || !engine) return;
  $("q").value = question;
  const t0 = performance.now();
  const queryVec = embed ? await embed(question) : null;
  const ans = engine.answer(question, { queryVec });
  const total = performance.now() - t0;
  const thr = engine.cfg.min_coverage;
  const verdict = ans.refused
    ? `<span class="verdict no">🛑 Refused: out of scope</span>`
    : `<span class="verdict ok">✅ Grounded · ${ans.cited.length} citation${ans.cited.length === 1 ? "" : "s"}</span>`;
  $("answer").innerHTML = `<div class="q">${escapeHtml(question)}</div>
    ${ans.refused ? `<p class="refusal">${escapeHtml(ans.text)}</p>` : renderMarkdown(ans.text)}
    ${verdict}
    <div class="trace">retrieval: ${ans.mode === "hybrid" ? "hybrid (BM25 + MiniLM, RRF)" : "BM25 keyword"} · top ${ans.sources.length} chunks<br>
    guardrail: query coverage ${ans.coverage.toFixed(2)} ${ans.coverage >= thr ? "≥" : "<"} ${thr.toFixed(2)} → ${ans.refused ? "refuse" : "answer"}<br>
    latency: ${total.toFixed(0)} ms in your browser</div>`;
  renderSources(ans);
}

async function loadNeural(cfg) {
  if (!cfg.embedding_file || !cfg.browser_model) return;
  try {
    setStatus("Keyword search ready · loading MiniLM for hybrid search…", true);
    const [buf, lib] = await Promise.all([
      fetch(`data/${cfg.embedding_file}`).then((r) => {
        if (!r.ok) throw new Error(`embeddings ${r.status}`);
        return r.arrayBuffer();
      }),
      import(TRANSFORMERS_CDN),
    ]);
    const extractor = await lib.pipeline("feature-extraction", cfg.browser_model);
    engine.embeddings = new Float32Array(buf);
    embed = async (text) => (await extractor(text, { pooling: "mean", normalize: true })).data;
    await embed("warm up");
    setStatus(`Hybrid search ready · ${engine.chunks.length.toLocaleString()} chunks`, true);
  } catch (err) {
    console.warn("Neural model unavailable, staying on keyword search:", err);
    engine.embeddings = null;
    setStatus(`Keyword search ready · ${engine.chunks.length.toLocaleString()} chunks`, true);
  }
}

async function main() {
  for (const ex of EXAMPLES) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = ex;
    b.onclick = () => ask(ex);
    $("examples").appendChild(b);
  }
  $("ask").onsubmit = (e) => {
    e.preventDefault();
    ask($("q").value);
  };
  const index = await (await fetch("data/index.json")).json();
  engine = new Engine(index);
  $("go").disabled = false;
  setStatus(`Keyword search ready · ${engine.chunks.length.toLocaleString()} chunks`, true);
  loadNeural(index.config);
}

main().catch((err) => {
  console.error(err);
  setStatus("Failed to load the index");
});
