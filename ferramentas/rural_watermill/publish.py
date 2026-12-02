"""Publish only an inspected, hash-bound staging revision; never build geometry."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/rural-watermill'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def verify(expected):
    claim_path = ROOT / 'ferramentas/rural_watermill/ownership.json'
    claim = load(claim_path)
    assert claim['id'] == 'rural_watermill' and claim['owner'] == 'fountain-follow-on-watermill'
    candidate = OUT / 'mill_a.glb'
    assert sha(candidate) == expected == sha(OUT / 'mill_b.glb'), 'Staging revisions differ'
    resource = module('watermill_resource_publication', ROOT / 'ferramentas/forest_lookout_tower/validate.py')
    sources = load(OUT / 'sources.json')
    assert len(sources) == 12 and len({s['path'] for s in sources}) == 12
    for source in sources:
        assert sha(ROOT / source['path']) == source['sha256']
    strict = resource.check(candidate, [ROOT / s['path'] for s in sources])
    assert strict['status'] == 'pass' and strict['sha256'] == expected
    assert strict['tangent_audit']['passed']
    materials = module('watermill_published_material_identity', ROOT / 'ferramentas/rural_watermill/material_checks.py').check(candidate)
    assert materials['passed'] and materials['sha256'] == expected
    joints = module('watermill_published_joint_geometry', ROOT / 'ferramentas/rural_watermill/joint_checks.py').check(candidate)
    assert joints['passed'] and joints['sha256'] == expected and not joints['same_facing_coplanar_overlaps']
    reports = {}
    for name, hash_key in [('geometry-report', 'input_sha256'), ('support-report', 'input_sha256'),
                           ('normal-report', 'sha256'), ('wheel-report', 'input_sha256')]:
        report = load(OUT / (name + '.json'))
        assert report['pass'] and report[hash_key] == expected, name + ' stale or failed'
        if 'self_test' in report:
            assert report['self_test']['pass'], name + ' controls failed'
        reports[name] = sha(OUT / (name + '.json'))
    repeat = load(OUT / 'determinism.json')
    # Parent's independent final receipt freezes both candidate bytes and recipe dependencies.
    assert repeat['passed'] and repeat['sha256'] == expected
    for rel, digest in repeat['dependencies'].items():
        assert sha(ROOT / rel) == digest, 'Recipe changed: ' + rel
    render = load(OUT / 'render-report.json')
    assert render['source_sha256'] == expected
    assert render['script_sha256'] == sha(ROOT / 'ferramentas/rural_watermill/render.py')
    views = {'whole', 'opposite', 'top', 'detail'}
    assert len(render['images']) == 4 and set(render['images']) == views
    assert set(render['view_records']) == views
    for view, digest in render['images'].items():
        image = OUT / (view + '.png')
        assert sha(image) == digest
        record = render['view_records'][view]
        assert record['source_sha256'] == expected and record['sha256'] == digest
        with Image.open(image) as decoded:
            decoded.load()
            assert decoded.size == (1100, 1100)
    inspection = load(OUT / 'visual-inspection.json')
    assert inspection['source_sha256'] == expected and inspection['technical_preview_inspected']
    assert inspection['images'] == render['images']
    assert not inspection['human_appearance_approved']
    inventory = module('watermill_independent_inventory', ROOT / 'output/independent-structures-batch/verify_delivery.py').glb_inventory(candidate)
    assert inventory['meshes'] == strict['meshes'] == len(load(OUT / 'normal-report.json')['objects'])
    assert load(claim_path) == claim
    return claim, candidate, sources, inventory, reports

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    expected = args.expected_sha256
    assert len(expected) == 64 and all(c in '0123456789abcdef' for c in expected)
    claim, candidate, sources, inv, reports = verify(expected)
    if args.check_only:
        print(json.dumps({'passed': True, 'check_only': True, 'sha256': expected}))
        return
    model = ROOT / claim['model']
    meta = model.with_suffix('.asset.json')
    assert not model.exists() and not meta.exists(), 'Refusing to overwrite a publication'
    metadata = {'id': claim['id'], 'label': claim['label'], 'sha256': expected,
                'meshes': inv['meshes'], 'triangles': inv['triangles'], 'bounds_gltf': inv['bounds'],
                'dimensions_gltf': inv['dimensions'],
                'provenance': {'method': 'Original local script-authored Mixar/bpy geometry, not GUI hand modeling or external generation',
                               'material_sources': sources,
                               'mineral_finish': 'Concrete-floor maps used as a stone-like artistic approximation, not a scanned stone wall'},
                'scope': claim['scope'], 'human_appearance_approved': False, 'engine_integration': False,
                'limitations': ['Static exterior; no water, milling, animation or gameplay.',
                                'Finite sampled contact and gap tests; not structural or continuous physical proof.',
                                'Simple polygonal wheel, hard edges and repeated wood texture.']}
    model.parent.mkdir(parents=True, exist_ok=True)
    pending = model.with_suffix('.glb.pending')
    pending_meta = meta.with_suffix('.json.pending')
    with pending.open('xb') as stream:
        stream.write(candidate.read_bytes()); stream.flush(); os.fsync(stream.fileno())
    assert sha(pending) == expected and load(ROOT / 'ferramentas/rural_watermill/ownership.json') == claim
    with pending_meta.open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, ensure_ascii=False, indent=2); stream.flush(); os.fsync(stream.fileno())
    assert not model.exists() and not meta.exists()
    pending.rename(model)
    try:
        pending_meta.rename(meta)
    except Exception:
        if sha(model) == expected:
            model.rename(pending)
        raise
    assert sha(model) == expected and load(meta) == metadata
    receipt = {'passed': True, 'sha256': expected, 'model': claim['model'], 'meshes': inv['meshes'],
               'triangles': inv['triangles'], 'source_reports': reports,
               'render': 'render-report.json', 'dimensions_gltf': inv['dimensions'],
               'publication': 'First publication with exclusive temporary files; not a crash-atomic two-file transaction'}
    (OUT / 'parent-publication.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(receipt, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
