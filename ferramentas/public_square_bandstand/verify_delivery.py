"""Verify the bandstand's final hashes, renders, browser and preservation scope."""
from pathlib import Path
import hashlib
import json
import re
from PIL import Image
import audit_export as api

ROOT = api.ROOT
OUT = ROOT / 'output/public-square-bandstand'
MODEL = api.MODEL
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
claim = json.loads((Path(__file__).parent / 'ownership.json').read_text(encoding='utf-8'))
assert claim['token'] == '3bc4ea987a1a44deae94238a6fcf104e'
meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
assert sha(MODEL) == meta['sha256']
audit = api.audit()
assert audit['passed'], audit
assert audit['glb']['statistics']['meshes'] == meta['meshes']
assert audit['glb']['statistics']['triangles'] == meta['triangles']
for source in meta['sources']:
    assert sha(ROOT / source['path']) == source['sha256']
builds = json.loads((MODEL.parent / 'build-audit.json').read_text(encoding='utf-8'))
assert builds['identical'] and len(builds['results']) == 2
for row in builds['results']:
    assert row['sha256'] == sha(MODEL) and row['idempotent']
    raw = MODEL.parent / row['repair']['raw_control']
    assert sha(raw) == row['repair']['raw_sha256']
    assert not api.audit(raw)['tangent']['passed']
render = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
assert render['model_sha256'] == sha(MODEL)
assert render['script_sha256'] == sha(Path(__file__).parent / 'render.py')
assert {row['view'] for row in render['images']} == {'hero', 'reverse', 'roof', 'detail'}
for row in render['images']:
    path = ROOT / row['file']
    assert sha(path) == row['sha256']
    with Image.open(path) as image:
        image.load()
        assert image.size == (1000, 650)
board = json.loads((OUT / 'board-manifest.json').read_text(encoding='utf-8'))
assert board['model_sha256'] == sha(MODEL)
assert board['sha256'] == sha(ROOT / board['file'])
with Image.open(ROOT / board['file']) as image:
    image.load()
browser = json.loads((OUT / 'viewer/browser-validation.json').read_text(encoding='utf-8'))
assert browser['sha256'] == sha(MODEL) and browser['orbit'] and browser['zoom']
assert not browser['render_errors']
assert [row['mode'] for row in browser['results']] == ['close', 'crash', 'unchanged-reopen']
for row in browser['results']:
    assert row['sha256'] == sha(MODEL)
    assert all(row[key] for key in ('listener_closed', 'supervisor_closed', 'browser_closed'))
for name in ('hero', 'front', 'reverse', 'top'):
    with Image.open(OUT / 'viewer' / ('browser-' + name + '.png')) as image:
        image.load()
baseline = json.loads((OUT / 'protected-baseline.json').read_text(encoding='utf-8'))
drift = [{'path': path, 'prior_sha256': digest, 'current_sha256': sha(ROOT / path) if (ROOT / path).is_file() else None}
         for path, digest in baseline.items() if not (ROOT / path).is_file() or sha(ROOT / path) != digest]
# Do not restore files belonging to another live chat. Report drift separately.
assert all(row['path'] in ('assets/environment_3d/soviet_housing/bloco_baixo_video_conservado.glb',
                          'assets/environment_3d/soviet_housing/bloco_baixo_video_envelhecido.glb') for row in drift), drift
log = (OUT / 'final-tests.log').read_text(encoding='utf-8')
assert re.search(r'\nOK\s*$', log) and 'skipped' not in log and 'FAILED' not in log
tests = int(re.search(r'Ran (\d+) tests', log).group(1))
report = {
    'status': 'visual_resource_delivered_human_engine_integration_pending',
    'designs': 1, 'state_glbs': 1, 'columns': 8,
    'model': MODEL.relative_to(ROOT).as_posix(), 'sha256': sha(MODEL),
    'meshes': meta['meshes'], 'triangles': meta['triangles'],
    'dimensions_m_z_up': meta['dimensions_m_z_up'],
    'model_bytes': MODEL.stat().st_size,
    'decoded_embedded_images': audit['glb']['statistics']['decoded_images'],
    'tests_passed': tests, 'inspection_renders': len(render['images']),
    'deterministic_builds': 2, 'browser_modes_verified': len(browser['results']),
    'baseline_total': len(baseline), 'baseline_unchanged': len(baseline) - len(drift),
    'baseline_divergences_not_restored': drift,
    'central_STOP_preserved': Path('C:/Projects/regression-automation/state/STOP').exists(),
    'godot_import_and_regression': 'not_launched_STOP_preserved',
    'main_catalog_republished': False,
    'viewer_html_bytes': (OUT / 'viewer/review.html').stat().st_size,
    'shared_renderer_source_bytes': (ROOT / 'ferramentas/catalog_ui/viewer.js').stat().st_size,
    'shared_vendor_bytes': (ROOT / 'ferramentas/catalog_ui/vendor.js').stat().st_size,
    'known_build_limitation': 'build_all exports into active path, no transactional publication or automatic rollback; archive before rebuilding',
    'limitations': ['Analytic paint/metal and concrete maps; uniform finish and sharp edges remain.',
                    'Finite geometric checks, not accessibility or structural certification.',
                    'Godot, collision, LODs, integration and aesthetic approval pending.']
}
(OUT / 'delivery.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
