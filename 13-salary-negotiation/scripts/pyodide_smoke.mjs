// Proves the Python package runs inside Pyodide (the same engine the browser uses).
// Run after `python3 scripts/build_site.py`:  node scripts/pyodide_smoke.mjs
import { readFileSync } from "node:fs";
import { loadPyodide } from "pyodide";

const py = await loadPyodide();
const files = JSON.parse(readFileSync("dist/py/files.json", "utf8"));
py.FS.mkdirTree("/home/pyodide/negotiate");
for (const f of files) py.FS.writeFile(`/home/pyodide/negotiate/${f}`, readFileSync(`dist/py/negotiate/${f}`, "utf8"));
py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
const api = py.pyimport("negotiate.api");
let st = JSON.parse(api.new_game("swe-offer", 7));
while (!st.done) {
  const a = st.coach.advice;
  st = JSON.parse(st.is_final || !a || a.ask <= st.offer ? api.move(st.id, "accept", 0) : api.move(st.id, "ask", a.ask));
}
const m = st.summary;
console.log(`Pyodide ${py.version}: ${m.outcome} at $${m.salary} (hidden limit $${m.limit}), ${st.events.length} messages`);
if (m.outcome !== "deal" || m.salary < 0.9 * m.limit) process.exit(1);
