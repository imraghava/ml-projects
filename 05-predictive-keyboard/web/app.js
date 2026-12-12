import { Keyboard } from "./engine.js";

const $ = (id) => document.getElementById(id);
const EXAMPLES = ["you can declare the ", "the request ", "to return a ", "a pydantic model ", "in the path operation "];
let kb, current = [], keys = 0;

function render() {
  const ta = $("text");
  const { words, prefix } = Keyboard.parse(ta.value.slice(0, ta.selectionStart));
  current = kb.suggest(words, prefix, 3);
  $("chips").innerHTML = [0, 1, 2]
    .map((i) => `<button class="chip" data-i="${i}" ${current[i] ? "" : "disabled"}><kbd>${i + 1}</kbd>${current[i] || "–"}</button>`)
    .join("");
  document.querySelectorAll(".chip").forEach((b) => (b.onclick = () => accept(+b.dataset.i)));
  const chars = ta.value.length;
  $("typed").textContent = keys;
  $("chars").textContent = chars;
  $("saved").textContent = chars ? `${Math.max(0, Math.round(100 * (1 - keys / chars)))}%` : "0%";
}

function accept(i) {
  const w = current[i];
  if (!w) return;
  const ta = $("text"), pos = ta.selectionStart;
  const before = ta.value.slice(0, pos), after = ta.value.slice(pos);
  const { prefix } = Keyboard.parse(before);
  const head = before.slice(0, before.length - prefix.length);
  ta.value = head + w + " " + after;
  ta.selectionStart = ta.selectionEnd = head.length + w.length + 1;
  keys += 1;
  ta.focus();
  render();
}

async function main() {
  kb = new Keyboard(await (await fetch("model.json")).json());
  const ta = $("text");
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Tab") { e.preventDefault(); accept(0); return; }
    if (["1", "2", "3"].includes(e.key) && current[+e.key - 1]) { e.preventDefault(); accept(+e.key - 1); return; }
    if (e.key.length === 1 || e.key === "Backspace") keys += 1;
  });
  ta.addEventListener("input", render);
  ta.addEventListener("click", render);
  ta.addEventListener("keyup", (e) => { if (e.key.startsWith("Arrow")) render(); });
  for (const ex of EXAMPLES) {
    const b = document.createElement("button");
    b.textContent = ex.trim() + "…";
    b.onclick = () => { ta.value = ex; keys = 0; ta.focus(); ta.selectionStart = ta.selectionEnd = ex.length; render(); };
    $("examples").appendChild(b);
  }
  window.__kb = kb; // used by the automated UI test
  render();
}
main();
