// Checks that the browser model (fragment-model.js + models/model.json) gives the same answers as ML.NET in C#
// on every test block.     node scripts/parity.js
const fs = require('fs');
const path = require('path');
const FM = require('../src/FragmentDetective.Web/wwwroot/fragment-model.js');
const root = path.resolve(__dirname, '..');
const model = JSON.parse(fs.readFileSync(path.join(root, 'models', 'model.json')));
const ref = JSON.parse(fs.readFileSync(path.join(root, 'models', 'parity_reference.json')));
const bin = fs.readFileSync(path.join(root, 'data', 'fragments.bin'));
let same = 0, maxDiff = 0;
for (const r of ref) {
  const block = bin.subarray(r.index * 512, (r.index + 1) * 512);
  const g = FM.predict(model, block);
  if (g.type === r.type) { same++; maxDiff = Math.max(maxDiff, Math.abs(g.confidence - r.confidence)); }
}
const share = same / ref.length;
console.log(`browser = C# on ${same} of ${ref.length} test blocks (${(100 * share).toFixed(2)}%); largest confidence difference ${maxDiff.toExponential(2)}`);
if (share < 0.995) { console.error('parity check failed'); process.exit(1); }
