/* Reuse the proven acceptance observer without editing the previous asset. */
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const Module = require('module');
const sourcePath = path.resolve(__dirname, '../rural_watermill/verify_browser.cjs');
let source = fs.readFileSync(sourcePath, 'utf8');
const pairs = [
  ['output/rural-watermill', 'output/freight-storage-container'],
  ['tools.rural_watermill.review', 'tools.freight_storage_container.review'],
  ['assets/environment_3d/rural_watermill/moinho_rural.glb', 'assets/environment_3d/freight_storage_container/conteiner_carga.glb'],
  ['Abrir modelo Moinho rural.vbs', 'Abrir modelo Conteiner de carga.vbs'],
  ["includes('rural_watermill')", "includes('freight_storage_container')"],
  ["model:'rural-watermill'", "model:'freight-storage-container'"]
];
for (const [oldValue, newValue] of pairs) {
  assert.equal(source.split(oldValue).length - 1, 1, 'Acceptance contract changed: ' + oldValue);
  source = source.replace(oldValue, newValue);
}
assert(!source.includes('rural_watermill') && !source.includes('rural-watermill'), 'Old target remains in acceptance observer');
const adapted = new Module(__filename, module);
adapted.filename = __filename;
adapted.paths = module.paths;
adapted._compile(source, __filename);
