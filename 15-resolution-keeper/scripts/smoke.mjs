// Loads the compiled Kotlin/JS engine in Node and checks it gives the same answers as the JVM build.
//   node scripts/smoke.mjs build/js/resolution.js
import { readFileSync } from "node:fs";

const file = process.argv[2] ?? "build/js/resolution.js";
const resolution = new Function(readFileSync(file, "utf8") + "\nreturn resolution;")();
const results = JSON.parse(readFileSync(new URL("../reports/results.json", import.meta.url)));
const fail = (msg) => { console.error("smoke: FAIL " + msg); process.exit(1); };

const p = JSON.parse(resolution.predict(results.smoke.history, 0, false));
if (p.chance !== results.smoke.chance) fail(`predict gave ${p.chance}, the JVM gave ${results.smoke.chance}`);
const s = JSON.parse(resolution.simulate(0.8, 0.2, 5));
if (s.did.length !== 70 || s.strength.length !== 70) fail("simulate should return 70 days");
if (s.did !== results.smoke.simulate_did) fail("simulate differs from the JVM: " + s.did);
const c = JSON.parse(resolution.cohort(0.25, 100, 1));
if (c.with.length !== 8 || c.with.some((v, i) => v < c.without[i])) fail("cohort: a stake should never hurt");
const t0 = Date.now();
const t = JSON.parse(resolution.trainAgain(2000, 77));
if (!(t.auc > 0.75)) fail("re-training in JavaScript gave AUC " + t.auc);
console.log(`smoke: ok (predict ${p.chance} matches the JVM, re-trained in JS: AUC ${t.auc} in ${Date.now() - t0} ms)`);
