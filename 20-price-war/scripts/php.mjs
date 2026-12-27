// Runs a PHP file of this project with PHP compiled to WebAssembly (php-wasm, the PHP WordPress Playground uses),
// under Node: the same PHP binary family the page runs in the browser.
//   node scripts/php.mjs tests/run_tests.php
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, relative, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { PHP } from '@php-wasm/universal';
import { loadNodeRuntime } from '@php-wasm/node';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const APP = '/app';
const script = process.argv[2];
if (!script) {
  console.error('usage: node scripts/php.mjs <file.php> [args]');
  process.exit(2);
}

const php = new PHP(await loadNodeRuntime('8.3', { emscriptenOptions: { processId: 1 } }));
function copy(dir) {
  const src = join(ROOT, dir);
  if (!existsSync(src)) return;
  for (const name of readdirSync(src)) {
    const p = join(src, name);
    const dst = join(APP, relative(ROOT, p));
    if (statSync(p).isDirectory()) {
      php.mkdir(dst);
      copy(relative(ROOT, p));
    } else {
      php.writeFile(dst, readFileSync(p));
    }
  }
}
php.mkdir(APP);
for (const d of ['lib', 'tests', 'train', 'build', 'reports']) {
  php.mkdir(join(APP, d));
  copy(d);
}
php.mkdir('/tmp');
const res = await php.run({ scriptPath: join(APP, script), env: { PRICEWAR_WASM: '1' } });
process.stdout.write(res.text);
if (res.errors) process.stderr.write(res.errors);
process.exit(res.exitCode ?? 0);
