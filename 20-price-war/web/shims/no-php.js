// Other PHP versions are not bundled (see vite.config.js).
export async function getPHPLoaderModule() {
  throw new Error('only PHP 8.3 is bundled');
}
export async function getIntlExtensionPath() {
  throw new Error('only PHP 8.3 is bundled');
}
