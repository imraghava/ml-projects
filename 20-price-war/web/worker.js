// Runs PHP (compiled to WebAssembly by WordPress Playground's php-wasm) in a Web Worker, so the page stays smooth
// while the shops learn. The page sends JSON requests; PHP answers with JSON; this file only passes them along.
import { PHP } from '@php-wasm/universal';
import { loadWebRuntime } from '@php-wasm/web';

const FILES = ['autoload', 'Market', 'Session', 'Bots', 'Json', 'App'];
let php = null;

const RUN = `<?php
require '/app/PriceWar/autoload.php';
try {
  $req = json_decode(file_get_contents('/app/req.json'), true, flags: JSON_THROW_ON_ERROR);
  echo PriceWar\\Json::encode(['ok' => PriceWar\\App::handle($req, '/app')]);
} catch (Throwable $e) {
  echo json_encode(['error' => $e->getMessage()]);
}`;

async function boot(base) {
  const t0 = performance.now();
  php = new PHP(await loadWebRuntime('8.3', { emscriptenOptions: { processId: 1 } }));
  php.mkdir('/app/PriceWar');
  const texts = await Promise.all(FILES.map((f) => fetch(new URL(`php/PriceWar/${f}.php`, base)).then((r) => r.text())));
  FILES.forEach((f, i) => php.writeFile(`/app/PriceWar/${f}.php`, texts[i]));
  php.writeFile('/app/agents.json', await fetch(new URL('agents.json', base)).then((r) => r.text()));
  const v = await php.run({ code: '<?php echo PHP_VERSION;' });
  return { version: v.text, ms: Math.round(performance.now() - t0) };
}

async function call(req) {
  php.writeFile('/app/req.json', JSON.stringify(req));
  const res = await php.run({ code: RUN });
  const out = JSON.parse(res.text);
  if (out.error) throw new Error(out.error);
  return out.ok;
}

let queue = Promise.resolve();
self.onmessage = (e) => {
  const { id, type, req, base } = e.data;
  queue = queue.then(async () => {
    try {
      const result = type === 'boot' ? await boot(base) : await call(req);
      self.postMessage({ id, result });
    } catch (err) {
      self.postMessage({ id, error: String(err && err.message ? err.message : err) });
    }
  });
};
