"""Record independent ladder acceptance; keep producer receipts historical."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/industrial-wall-ladder'
TOOLS = ROOT / 'ferramentas/industrial_wall_ladder'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    destination = OUT / 'parent-delivery.json'
    if destination.exists():
        raise FileExistsError(destination)
    model = ROOT / 'assets/environment_3d/industrial_wall_ladder/escada_vertical.glb'
    h = sha(model)
    assert h == '93f35f185d97b3a903c06c43c558701b6032234e8e7e4afec7bd1aa1d21db525'
    publication = json.loads((OUT / 'viewer/publication.json').read_text(encoding='utf-8'))
    audit = json.loads((OUT / 'producer/audits/parent-canonical.json').read_text(encoding='utf-8'))
    browser = json.loads((OUT / 'viewer/browser-validation.json').read_text(encoding='utf-8'))
    manifest_path = OUT / 'producer/renders/lighting-02/manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert publication['passed'] is True and publication['sha256'] == h
    assert audit['passed'] is True and audit['sha256'] == h and not audit['errors']
    assert browser['sha256'] == h and not browser['errors']
    assert browser['adapter_sha256'] == sha(TOOLS / 'review.py')
    assert all(browser[k] is True for k in ('orbit', 'zoom', 'reset_framing'))
    assert {r['mode'] for r in browser['results']} == {'close', 'crash', 'unchanged-reopen'}
    for result in browser['results']:
        assert result['launcher_exit'] == 0
        assert all(result[k] is True for k in ('listener_closed', 'supervisor_closed', 'browser_closed'))
    assert manifest['sha256'] == h and sha(Path(manifest['model'])) == h
    assert manifest['recipe_sha256'] == sha(TOOLS / 'render_staging.py')
    images = []
    for name, row in manifest['images'].items():
        images.append({'path': str((manifest_path.parent / name).relative_to(ROOT)), 'sha256': row['sha256'], 'stage': 'Mixar reimport'})
    for name, digest in browser['artifacts'].items():
        images.append({'path': str((OUT / 'viewer' / name).relative_to(ROOT)), 'sha256': digest, 'stage': 'real launcher WebGL'})
    assert len(images) == 7
    for row in images:
        path = ROOT / row['path']
        assert sha(path) == row['sha256']
        with Image.open(path) as image:
            image.load()
            row['dimensions'] = list(image.size)
        row['parent_pixels_inspected'] = True
    runs = []
    logs = OUT / 'parent-final-tests-02'
    logs.mkdir(exist_ok=False)
    for name in ('test_delivery.py', 'test_clearance_gate.py'):
        run = subprocess.run([sys.executable, str(TOOLS / name)], cwd=ROOT, capture_output=True, text=True)
        log = logs / name.replace('.py', '.log')
        with log.open('x', encoding='utf-8') as target:
            target.write(run.stdout + run.stderr)
        if run.returncode:
            raise RuntimeError(run.stdout + run.stderr)
        runs.append({'command': [sys.executable, str(TOOLS / name)], 'exit_code': run.returncode, 'log': str(log.relative_to(ROOT)), 'sha256': sha(log)})
    evidence = [OUT / p for p in ('viewer/publication.json', 'viewer/browser-validation.json', 'producer/audits/parent-canonical.json', 'producer/runs/repeatability-01/receipt.json', 'producer/clearance-supplement/receipt.json', 'parent-preservation.json')]
    evidence += [TOOLS / 'review.py', ROOT / 'ferramentas/catalog_ui/viewer.js', ROOT / 'ferramentas/catalog_ui/vendor.js', manifest_path]
    report = {
        'id': 'industrial_wall_ladder', 'sha256': h,
        'reviewer': 'parent assistant', 'stage': 'independent canonical audit and offline/final WebGL pixels inspected',
        'evidence': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p)} for p in evidence],
        'images': images, 'test_runs': runs, 'unit_tests': 7,
        'interfaces': len(audit['joint_areas']), 'pairs': audit['pairs_checked'], 'audit_controls': len(audit['controls']),
        'viewer_entry_html_bytes': (OUT / 'viewer/review.html').stat().st_size,
        'model_bytes': model.stat().st_size,
        'visual_findings': ['Eight square-section rungs and four stand-offs on an independent panel and plinth.', 'Simple sharp-edged solids and analytical materials; no fasteners or surface wear authored.', 'Parent changed only local fill lighting and rear camera; original presentation archived in pre-parent-fill. Canonical and sidecar unchanged.', 'Rear panel now readable but still dark; front self-shadows remain hard. Rear view naturally hides the ladder. One stand-off remains partly shaded in offline detail.'],
        'preservation': json.loads((OUT / 'parent-preservation.json').read_text(encoding='utf-8')),
        'human_approval': 'pending', 'engine_integration': 'pending', 'main_catalog_browser_acceptance': 'pending',
        'scope': 'Static visual resource, not climb gameplay, collision, engineering, ergonomics, load or safety certification.'
    }
    with destination.open('x', encoding='utf-8') as target:
        json.dump(report, target, indent=2, ensure_ascii=False, allow_nan=False)
    assert json.loads(destination.read_text(encoding='utf-8')) == report
    print(json.dumps({'model_sha256': h, 'images_inspected': len(images), 'unit_tests': 7, 'html_bytes': report['viewer_entry_html_bytes'], 'model_bytes': report['model_bytes'], 'interfaces': report['interfaces'], 'controls': report['audit_controls']}, indent=2))


if __name__ == '__main__':
    main()
