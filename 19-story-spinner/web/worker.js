// Runs Ruby (ruby.wasm) in a background thread so the page stays responsive while a story is written.
// Messages in:  {type: "init"} | {type: "spin", args} | {type: "who", text}
// Messages out: {type: "status", text} | {type: "ready", info} | {type: "chunk", data} | {type: "who", data} | {type: "error", text}
importScripts("vendor/browser.umd.js");

const RUBY_FILES = ["text", "vocab", "kneser_ney", "corpus", "spinner", "json", "app"];
let vm = null;
let spinId = 0;

async function compileRuby() {
  const res = await fetch("vendor/ruby.wasm");
  if (!res.ok) throw new Error("could not load ruby.wasm (" + res.status + ")");
  try {
    return await WebAssembly.compileStreaming(res.clone());
  } catch (e) {
    // some servers (and the Android app's local server) don't label .wasm files; compile from the bytes instead
    return await WebAssembly.compile(await res.arrayBuffer());
  }
}

async function init() {
  postMessage({ type: "status", text: "Starting Ruby (ruby.wasm, about 16 MB the first time)\u2026" });
  const module = await compileRuby();
  const made = await self["ruby-wasm-wasi"].DefaultRubyVM(module, { consolePrint: false });
  vm = made.vm;
  vm.eval('require "js"');
  for (const f of RUBY_FILES) {
    const code = await (await fetch("ruby/story/" + f + ".rb")).text();
    vm.eval(code);
  }
  postMessage({ type: "status", text: "Loading the trained models\u2026" });
  self.modelB64 = await (await fetch("models.b64")).text();
  const info = vm.eval('Story::App.load_models(JS.global[:modelB64].to_s.unpack1("m"))').toString();
  self.modelB64 = null;
  vm.eval("GC.start");
  postMessage({ type: "ready", info: JSON.parse(info), ruby: vm.eval("RUBY_VERSION").toString() });
}

function spin(args) {
  const id = ++spinId;
  self.args = args;
  vm.eval(`a = JS.global[:args]
    Story::App.start_story(prompt: a[:prompt].to_s, style: a[:style].to_s, blend: a[:blend].to_s,
      weight: a[:weight].to_s.to_f, length: a[:length].to_s.to_i, temperature: a[:temperature].to_s.to_f,
      seed: a[:seed].to_s.to_i)`);
  const step = () => {
    if (id !== spinId) return; // a newer story was started
    const data = JSON.parse(vm.eval("Story::App.continue_story(6)").toString());
    postMessage({ type: "chunk", id, data });
    if (!data.done) setTimeout(step, 0);
  };
  step();
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === "init") await init();
    else if (m.type === "spin") spin(m.args);
    else if (m.type === "who") {
      self.whoText = m.text;
      postMessage({ type: "who", data: JSON.parse(vm.eval("Story::App.who_wrote(JS.global[:whoText].to_s)").toString()) });
    }
  } catch (err) {
    postMessage({ type: "error", text: String(err && err.message ? err.message : err) });
  }
};
