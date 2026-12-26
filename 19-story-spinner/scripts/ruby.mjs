// Runs a Ruby file with ruby.wasm (Ruby compiled to WebAssembly, the same build and the same WASI layer the
// browser uses) under Node:
//   node scripts/ruby.mjs tests/run_tests.rb [args...]
// The project folder (without node_modules, data and build outputs other than build/models.bin) is copied into an
// in-memory /app, so `require_relative` and File.read work as usual; writes stay in memory.
// (Node's own node:wasi crashes on big Ruby heaps, so this uses @bjorn3/browser_wasi_shim like the page does.)
import { readFile, readdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { ConsoleStdout, Directory, File, OpenFile, PreopenDirectory, WASI } from "@bjorn3/browser_wasi_shim";
import { RubyVM } from "@ruby/wasm-wasi";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SKIP = new Set(["node_modules", "data", "dist", "android", "demo", ".git"]);

async function snapshot(dir, top = true) {
  const m = new Map();
  for (const e of await readdir(dir, { withFileTypes: true })) {
    if (top && SKIP.has(e.name)) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) m.set(e.name, new Directory(await snapshot(p, false)));
    else if (e.isFile()) m.set(e.name, new File(await readFile(p)));
  }
  return m;
}

const [script, ...rest] = process.argv.slice(2);
if (!script) { console.error("usage: node scripts/ruby.mjs FILE.rb [args...]"); process.exit(2); }
const wasmPath = process.env.RUBY_WASM_FILE || path.join(root, "node_modules/@ruby/3.4-wasm-wasi/dist/ruby.wasm");
const module = await WebAssembly.compile(await readFile(wasmPath));
const fds = [
  new OpenFile(new File([])),
  ConsoleStdout.lineBuffered((l) => console.log(l)),
  ConsoleStdout.lineBuffered((l) => console.error(l)),
  new PreopenDirectory("/app", await snapshot(root)),
  new PreopenDirectory("/tmp", new Map()),
];
const wasi = new WASI(["ruby.wasm"], ["HOME=/tmp", "RUBY_WASM=1"], fds, { debug: false });
const { vm } = await RubyVM.instantiateModule({
  module, wasip1: wasi, args: ["ruby.wasm", "--disable-gems", "-EUTF-8", "-e_=0"],
});
const rel = (p) => (p.startsWith("/") ? p : "/app/" + p);
const argv = rest.map((a) => (a.startsWith("-") ? a : rel(a)));
const code = `
  $stdout.sync = true
  ARGV.replace(${JSON.stringify(argv)})
  $0 = ${JSON.stringify(rel(script))}
  Dir.chdir("/app")
  begin
    load $0
    0
  rescue SystemExit => e
    e.status
  rescue Exception => e
    $stderr.puts "#{e.class}: #{e.message}"
    $stderr.puts e.backtrace.first(15).join("\\n")
    1
  end
`;
const status = Number(vm.eval(code).toString());
process.exit(status);
