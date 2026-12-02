"""Reconcile only this kit's explicit states; never count other chats' models."""
from pathlib import Path
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[2]
TOOL = Path(__file__).parent
OUT = ROOT / 'output/hospital-wayfinding-lighting'
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect():
    scope = json.loads((TOOL / 'manifest.json').read_text(encoding='utf-8'))
    owner = json.loads((TOOL / 'ownership.json').read_text(encoding='utf-8'))
    if owner['owner'] != scope['owner']:
        raise ValueError('Scope ownership differs')
    audit_mod = module('wayfinding_audit', ROOT / 'ferramentas/fuel_station/validate.py')
    tangent_mod = module('wayfinding_tangents', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')
    rows, errors = [], []
    for item in scope['items']:
        for state in item['states']:
            slug = item['id'] + '__' + state
            path = ASSETS / (slug + '.glb')
            try:
                meta = json.loads(path.with_suffix('.asset.json').read_text(encoding='utf-8'))
                audit = audit_mod.Audit(path)
                result = audit.run()
                tangent = tangent_mod.audit_tangent_basis(audit)
                if result['errors'] or result['warnings'] or not tangent['passed']:
                    raise ValueError(json.dumps({'audit': result, 'tangents': tangent}))
                if sha(path) != meta['sha256'] or meta['meshes'] != result['statistics']['meshes'] or meta['triangles'] != result['statistics']['triangles']:
                    raise ValueError('Metadata/hash disagreement')
                for source in meta['sources']:
                    if sha(ROOT / source['path']) != source['sha256']:
                        raise ValueError('Material source changed: ' + source['path'])
                rows.append({'id': item['id'], 'state': state, 'slug': slug, 'label': meta['label'], 'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path), 'meshes': meta['meshes'], 'triangles': meta['triangles'], 'images': result['statistics']['decoded_images'], 'tangents': tangent})
            except Exception as exc:
                errors.append({'slug': slug, 'error': str(exc)})
    expected = {item['id'] + '__' + state for item in scope['items'] for state in item['states']}
    actual = {p.stem for p in ASSETS.glob('*.glb')}
    if actual != expected:
        errors.append({'inventory_difference': {'missing': sorted(expected - actual), 'unexpected': sorted(actual - expected)}})
    report = {'owner': owner['owner'], 'status': 'verified' if not errors else 'incomplete', 'designs': len(scope['items']), 'expected_state_files': len(expected), 'artifacts': rows, 'errors': errors, 'triangles_across_states': sum(r['triangles'] for r in rows), 'scope_sha256': sha(TOOL / 'manifest.json')}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'verified-inventory.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'designs': report['designs'], 'state_files': len(rows), 'triangles_across_states': report['triangles_across_states'], 'errors': errors}, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(collect())
