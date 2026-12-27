// Vite bundles the page and its Web Worker. php-wasm (WordPress Playground's PHP in WebAssembly) can load eight PHP
// versions in two builds each; these aliases keep only PHP 8.3, asyncify build (one 18 MB .wasm, works in every
// modern browser), so the site and the APK do not carry 290 MB of PHP binaries nobody loads.
import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const others = ['5-2', '7-4', '8-0', '8-1', '8-2', '8-4', '8-5'];

export default defineConfig({
  root: 'web',
  base: './',
  publicDir: 'public',
  resolve: {
    alias: [
      { find: /^@php-wasm\/web-8-3$/, replacement: here('./web/shims/php-8-3.js') },
      ...others.map((v) => ({ find: new RegExp(`^@php-wasm/web-${v}$`), replacement: here('./web/shims/no-php.js') })),
      { find: /^\.\/shared\/icu\.dat$/, replacement: here('./web/shims/no-php.js') }, // only for the intl extension
      { find: /^wasm-feature-detect$/, replacement: here('./web/shims/no-jspi.js') },
    ],
  },
  worker: { format: 'es' },
  build: {
    outDir: '../dist',
    emptyOutDir: true,
    target: 'es2022',
    chunkSizeWarningLimit: 4000,
    assetsInlineLimit: 0,
  },
});
