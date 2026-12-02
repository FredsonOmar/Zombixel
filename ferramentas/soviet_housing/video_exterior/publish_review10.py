"""Publish the inspected review10 pair after parent acceptance, without Godot integration."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-10'
BASE = OUT / 'baseline-review09'
OWNER = 'soviet-housing-conversation-video-exterior'
BOARDS = ('antes09-depois10.jpg', 'referencia-modelo-final10.jpg', 'dez-vistas-final10.jpg', 'detalhe-janelas10.jpg')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify():
    assert json.loads((OUT / 'production-claim.json').read_text())['owner'] == OWNER
    assert json.loads((OUT.parent / 'production-claim.json').read_text())['owner'] == OWNER
    staging = json.loads((OUT / 'final-review-10-staging.json').read_text())
    for group in ('models', 'renders', 'boards'):
        for row in staging[group]:
            assert sha(ROOT / row['path']) == row['sha256'], row['path']
            if group != 'models':
                with Image.open(ROOT / row['path']) as im:
                    im.load()
                    assert list(im.size) == row['size']
    det = json.loads((OUT / 'parent-determinism10.json').read_text())
    assert det['fresh_process'] and det['identical'] and det['exit_code'] == 0
    for row in det['models']:
        assert sha(row['candidate']) == sha(row['rebuilt']) == row['sha256']
    for path, expected in det['source_hashes'].items():
        assert sha(ROOT / path) == expected, path
    # The worker source record is retained verbatim. Only the parent output/owner
    # correction supersedes build.py; identical exports bind the earlier renders.
    for path, expected in staging['source_hashes'].items():
        if path != 'ferramentas/soviet_housing/video_exterior/build.py':
            assert sha(ROOT / path) == expected, path
    logs = {}
    for name, count in (('parent-tests10.log', 14), ('parent-scope-green.log', 3), ('parent-acceptance10.log', 4)):
        path = OUT / name
        text = path.read_text()
        assert int(re.search(r'Ran (\d+) tests', text).group(1)) == count
        assert text.rstrip().endswith('OK')
        logs[name] = {'tests': count, 'sha256': sha(path)}
    snapshot = json.loads((BASE / 'snapshot.json').read_text())
    assert len(snapshot) == 59
    for row in snapshot.values():
        assert sha(row['snapshot']) == row['sha256']
    protected = json.loads((OUT.parent / 'protected-before.json').read_text())
    assert len(protected) == 14 and all(sha(p) == value for p, value in protected.items())
    manifest = json.loads((OUT / 'final/manifest.json').read_text())
    prior = json.loads((BASE / 'output/soviet-housing-video-exterior/review-09/final/manifest.json').read_text())
    assert len(manifest['records']) == 2
    reviewed = []
    for row in manifest['records']:
        assert sha(row['model']) == row['model_sha256']
        previous = next(x for x in prior['records'] if x['variant'] == row['variant'])
        assert {v['view'] for v in row['renders']} == {'full', 'roof', 'entrada', 'sacadas', 'hero_vertical'}
        for view in row['renders']:
            assert sha(view['path']) == view['sha256']
            old = next(x for x in previous['renders'] if x['view'] == view['view'])
            assert all(view[k] == old[k] for k in ('camera_xyz', 'target_xyz', 'lens_mm'))
            reviewed.append({'path': view['path'], 'sha256': view['sha256'], 'model_sha256': row['model_sha256'], 'pixel_review': 'parent inspected exact final image; improvement remains provisional, no user aesthetic approval'})
    return staging, manifest, protected, logs, reviewed

def publish():
    target = OUT / 'final-review-10.json'
    if target.exists():
        raise RuntimeError('Immutable review10 already published')
    staging, manifest, protected, logs, reviewed = verify()
    baseline = json.loads((BASE / 'snapshot.json').read_text())
    prepared = []
    for row in manifest['records']:
        candidate = Path(row['model'])
        canonical = ROOT / 'assets/environment_3d/soviet_housing' / candidate.name
        relative = canonical.relative_to(ROOT).as_posix()
        assert sha(canonical) == baseline[relative]['sha256'], 'Canonical drift: ' + relative
        temporary = canonical.with_suffix('.review10.tmp')
        assert not temporary.exists()
        temporary.write_bytes(candidate.read_bytes())
        assert sha(temporary) == row['model_sha256']
        prepared.append((row, canonical, temporary, Path(baseline[relative]['snapshot'])))
    replaced = []
    try:
        for row, canonical, temporary, old in prepared:
            os.replace(temporary, canonical)
            replaced.append((canonical, old))
            assert sha(canonical) == row['model_sha256']
            row['candidate'] = row['model']
            row['model'] = str(canonical)
        report = {
            'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'status': 'bounded flanking-window refinement published; goal incomplete; aesthetic approval pending',
            'records': manifest['records'],
            'metrics': staging['models'],
            'tests': logs,
            'resource_geometry_tests': 14,
            'output_owner_tests': 3,
            'preservation_receipt_tests': 4,
            'render_count': len(reviewed),
            'pixel_review': reviewed,
            'boards': {name: sha(OUT / name) for name in BOARDS},
            'protected_models': protected,
            'baseline09_files_verified': len(baseline),
            'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in Path(__file__).parent.glob('*.py')},
            'worker_staging_manifest_sha256': sha(OUT / 'final-review-10-staging.json'),
            'render_manifest_sha256': sha(OUT / 'final/manifest.json'),
            'parent_rebuild_receipt_sha256': sha(OUT / 'parent-determinism10.json'),
            'source_provenance': 'Worker render exports reproduced byte-identically after parent corrected default output and current-owner guard; original worker receipts preserved.',
            'changes': ['Only flanking columns10/12 moved up1.25 artistic units; four openings and top/bottom infill per strip.', 'Left apertures center4.70 width1.45 height1.25; right center9.75 width.96 height1.18; not surveyed dimensions.', 'Panel joints/atlas repairs follow the stagger; external cosmetic case and supports raised together1.33 artistic units.', 'Current builder defaults to review10 staging and rejects foreign current owner.'],
            'preservation': ['Primary entry/pose08, central windows09, blue-white balcony06 and roof named meshes exactly preserved.', 'Materials unchanged; only facade atlas changed,29 other embedded images byte-identical.', 'Outside the two flanking strips, geometry matches after coordinate rounding to7 decimal places. Exact comparison contains96 added/96 removed triangles per condition from tiny numerical differences; not byte-identical geometry.'],
            'limits': ['Manual corner picks and homography diagnostic, not calibrated camera or metric reconstruction.', 'Upper infill inferred; no extra storeys or interiors.', 'Facade repairs still too regular/clean, glass uniform, other balconies and perspective differ from video.', 'No aesthetic acceptance, Godot import/runtime, optimization or complete collision validation.', 'Central STOP preserved; regression not rerun and not claimed GREEN.']
        }
        target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    except BaseException:
        for canonical, old in reversed(replaced):
            canonical.write_bytes(old.read_bytes())
            assert sha(canonical) == sha(old)
        raise
    print(json.dumps({'published': str(target), 'renders': len(reviewed), 'tests': logs, 'models': [{'path': row['model'], 'sha256': sha(row['model'])} for row in manifest['records']]}, indent=2))

if __name__ == '__main__':
    if sys.argv[1:] == ['--publish']:
        publish()
    else:
        raise SystemExit('Inspect exact current-hash images, then --publish')
