"""Reconcile the final garage delivery; does not build or launch an engine."""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
from PIL import Image
import audit_export
from test_roof_contacts import roof_gaps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/neighborhood-garage-row'
MODEL = audit_export.MODEL
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
claim = json.loads((Path(__file__).parent / 'ownership.json').read_text(encoding='utf-8'))
assert claim['token'] == 'b42d00b2a4a74860b7e771ec4612ddfc'
meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
assert sha(MODEL) == meta['sha256']
audit = audit_export.audit(MODEL)
assert audit['passed'], audit
for key in ('meshes', 'triangles'):
    assert audit['glb']['statistics'][key] == meta[key]
for source in meta['sources']:
    assert sha(ROOT / source['path']) == source['sha256']
renders = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
assert renders['model_sha256'] == sha(MODEL)
assert renders['script_sha256'] == sha(Path(__file__).parent / 'render.py')
assert {row['view'] for row in renders['images']} == {'hero', 'detail', 'reverse', 'roof'}
for row in renders['images']:
    file = ROOT / row['file']
    assert sha(file) == row['sha256']
    with Image.open(file) as image:
        image.load()
        assert image.size == (1000, 650)
board = json.loads((OUT / 'board-manifest.json').read_text(encoding='utf-8'))
assert board['model_sha256'] == sha(MODEL)
assert board['sha256'] == sha(ROOT / board['file'])
with Image.open(ROOT / board['file']) as image:
    image.load()
determinism = json.loads((OUT / 'determinism.json').read_text(encoding='utf-8'))
assert determinism['identical'] and len(determinism['results']) == 2
assert all(row['sha256'] == sha(MODEL) for row in determinism['results'])
raw = ROOT / determinism['results'][0]['tangent']['raw_control']
assert sha(raw) == determinism['results'][0]['tangent']['raw_sha256']
assert not audit_export.audit(raw)['tangent']['passed']
gaps = roof_gaps(MODEL)
assert len(gaps) == 16 and max(abs(row['gap_m']) for row in gaps) <= .0001
browser = json.loads((OUT / 'viewer/browser-validation.json').read_text(encoding='utf-8'))
assert browser['sha256'] == sha(MODEL) and browser['orbit'] and browser['zoom']
assert browser['render_errors'] == []
assert [row['mode'] for row in browser['results']] == ['close', 'crash', 'unchanged-reopen']
assert all(row['sha256'] == sha(MODEL) and row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'] for row in browser['results'])
for view in ('hero', 'front', 'reverse', 'top'):
    with Image.open(OUT / 'viewer' / ('browser-' + view + '.png')) as image:
        image.load()
baseline = json.loads((OUT / 'protected-baseline.json').read_text(encoding='utf-8'))
changed = [path for path, digest in baseline.items() if not (ROOT / path).is_file() or sha(ROOT / path) != digest]
assert not changed, changed
log = (OUT / 'final-tests.log').read_text(encoding='utf-8')
assert re.search(r'\nOK\s*$', log) and 'skipped' not in log and 'FAILED' not in log
tests = int(re.search(r'Ran (\d+) tests', log).group(1))
report = {
    'status': 'visual_resource_delivered_human_engine_integration_pending',
    'designs': 1, 'closed_bays': 3, 'state_glbs': 1,
    'model': MODEL.relative_to(ROOT).as_posix(), 'model_sha256': sha(MODEL),
    'meshes': meta['meshes'], 'triangles': meta['triangles'],
    'dimensions': meta['dimensions'], 'model_bytes': MODEL.stat().st_size,
    'decoded_embedded_images': audit['glb']['statistics']['decoded_images'],
    'tests_passed': tests, 'renders_verified': len(renders['images']),
    'source_maps_verified': len(meta['sources']), 'deterministic_builds': 2,
    'roof_contact_samples': gaps, 'browser_modes_verified': len(browser['results']),
    'baseline_files_preserved': len(baseline), 'changed_files': changed,
    'claim_verified': True,
    'central_STOP_preserved': Path('C:/Projects/regression-automation/state/STOP').exists(),
    'godot_import_and_regression': 'not_run_central_STOP_preserved',
    'main_catalog_republished': False,
    'viewer_html_bytes': (OUT / 'viewer/review.html').stat().st_size,
    'shared_viewer_source_bytes': (ROOT / 'ferramentas/catalog_ui/viewer.js').stat().st_size,
    'shared_vendor_bytes': (ROOT / 'ferramentas/catalog_ui/vendor.js').stat().st_size,
    'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in Path(__file__).parent.iterdir() if p.is_file() and p.suffix in ('.py', '.cjs')},
    'limitations': ['Exterior static only, no explorable interior or animation.',
                    'Finite geometric samples, not collision/navigation or structural certification.',
                    'Mineral wall texture repetition and sharp corners remain visible.',
                    'Godot, collision, LODs, integration and aesthetic approval pending.']
}
for name in ('parent-verification.json', 'delivery.json'):
    (OUT / name).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: value for key, value in report.items() if key not in ('roof_contact_samples', 'source_hashes')}, ensure_ascii=False, indent=2))
