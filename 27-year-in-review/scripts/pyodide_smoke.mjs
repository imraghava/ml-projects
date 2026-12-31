// Proves the Python package runs inside Pyodide (the same engine the browser uses) and gives the same answers.
// Run after `python3 scripts/build_site.py`:  node scripts/pyodide_smoke.mjs
import { readFileSync } from "node:fs";
import { loadPyodide } from "pyodide";

const py = await loadPyodide();
const files = JSON.parse(readFileSync("dist/py/files.json", "utf8"));
py.FS.mkdirTree("/home/pyodide/review");
py.FS.mkdirTree("/home/pyodide/data");
for (const f of files.code) py.FS.writeFile(`/home/pyodide/review/${f}`, readFileSync(`dist/py/review/${f}`, "utf8"));
for (const f of files.data) py.FS.writeFile(`/home/pyodide/data/${f}`, readFileSync(`dist/py/data/${f}`, "utf8"));
py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
const res = JSON.parse(readFileSync("reports/results.json", "utf8"));
const api = py.pyimport("review.api");
api.init("/home/pyodide/data");
const clusters = JSON.parse(api.clusters(res.clustering.k_chosen));
const same = JSON.stringify(clusters) === JSON.stringify(res.clustering.clusters);
const top = JSON.parse(api.recommend("[]", 1))[0];
console.log(`Pyodide ${py.version}: ${clusters.length} groups, same as CPython: ${same}; biggest gap: ${top.title.split(":")[0]}`);
if (!same || !top.title.startsWith(res.test.most_novel[0].title)) process.exit(1);
