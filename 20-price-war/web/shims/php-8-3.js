// PHP 8.3, the asyncify build only (see vite.config.js).
export async function getPHPLoaderModule() {
  return await import('../../node_modules/@php-wasm/web-8-3/asyncify/php_8_3.js');
}
export async function getIntlExtensionPath() {
  throw new Error('intl is not bundled');
}
export const jspi = async () => false;
