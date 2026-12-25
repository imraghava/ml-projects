// Runs an R script with webR (R compiled to WebAssembly) in Node, for machines without a native R:
//   node scripts/rscript.mjs tests/run_tests.R [args...]
// The current folder is mounted at /work and is R's working directory, so the script reads and writes real files.
// With a native R installed, `Rscript tests/run_tests.R` does exactly the same.
import { WebR } from "webr";

const root = process.cwd();
const [script, ...args] = process.argv.slice(2);
if (!script) { console.error("usage: node scripts/rscript.mjs <file.R> [args...]"); process.exit(2); }

const webR = new WebR({ interactive: false });
await webR.init();
await webR.FS.mkdir("/work");
await webR.FS.mount("NODEFS", { root }, "/work");
let status = 0;
let started = false;
const drain = (async () => {
  for (;;) {
    const m = await webR.read();
    if (m.type === "stdout" && !started) { started = m.data.includes("<<start>>"); continue; }
    if (m.type === "stdout" && m.data.includes("<<start>>")) continue;
    if (m.type === "stdout") process.stdout.write(m.data + "\n");
    else if (m.type === "stderr") process.stderr.write(m.data + "\n");
    else if (m.type === "closed") break;
  }
})();
const code = `
setwd("/work")
cat("<<start>>\\n")
.santa_args <- as.character(c(${args.map((a) => JSON.stringify(a)).join(", ")}))
commandArgs <- function(trailingOnly = FALSE) if (trailingOnly) .santa_args else c("R", "--args", .santa_args)
.ok <- tryCatch({ source(${JSON.stringify(script)}, echo = FALSE); TRUE },
  error = function(e) { message("Error: ", conditionMessage(e)); FALSE })
.ok`;
try {
  const res = await webR.evalRBoolean(code);
  if (!res) status = 1;
} catch (e) { console.error(e); status = 1; }
await new Promise((r) => setTimeout(r, 200));
webR.close();
process.exit(status);
