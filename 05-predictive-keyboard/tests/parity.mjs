// node parity.mjs <model.json> <cases.json>  → JSON list of suggestion lists
import { readFileSync } from "node:fs";
import { Keyboard } from "../web/engine.js";

const [modelPath, casesPath] = process.argv.slice(2);
const kb = new Keyboard(JSON.parse(readFileSync(modelPath, "utf8")));
const cases = JSON.parse(readFileSync(casesPath, "utf8"));
process.stdout.write(JSON.stringify(cases.map(([ctx, prefix]) => kb.suggest(ctx, prefix, 3))));
