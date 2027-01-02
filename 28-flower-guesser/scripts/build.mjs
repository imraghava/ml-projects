// Builds the static site into dist/: the web app, the model code, the data and the committed results, plus a
// service worker that caches every file (its version is a hash of the files, so a new build replaces the old cache).
//     node scripts/build.mjs
import { createHash } from "node:crypto";
import { cpSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const DIST = join(ROOT, "dist");
rmSync(DIST, { recursive: true, force: true });
cpSync(join(ROOT, "web"), DIST, { recursive: true });
cpSync(join(ROOT, "src", "knn.js"), join(DIST, "knn.js"));
cpSync(join(ROOT, "data", "iris.json"), join(DIST, "iris.json"));
cpSync(join(ROOT, "reports", "results.json"), join(DIST, "results.json"));

const walk = (d) => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
const assets = walk(DIST).map((p) => relative(DIST, p)).filter((p) => p !== "sw.js").sort();
const h = createHash("sha256");
for (const a of assets) h.update(a).update(readFileSync(join(DIST, a)));
const sw = readFileSync(join(DIST, "sw.js"), "utf8")
  .replace("__VERSION__", h.digest("hex").slice(0, 12))
  .replace("__ASSETS__", JSON.stringify(["./", ...assets], null, 2));
writeFileSync(join(DIST, "sw.js"), sw);
console.log(`Built dist/ with ${assets.length + 1} files`);
