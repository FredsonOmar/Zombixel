"""Read-only staged GLB audit. Usage: python -B ferramentas/bulk_material_storage_bays/audit_export.py [model.glb].
Writes output/bulk-material-storage-bays/build-audit.json; never repairs a GLB.
Tangent W correction is deliberately left to the producer after independent proof.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/bulk-material-storage-bays'
DEFAULT = OUT / 'staging/final-b.glb'
HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ownership():
    c = json.loads((HERE / 'ownership.json').read_text(encoding='utf8'))
    p = json.loads((HERE / 'production.json').read_text(encoding='utf8'))
    if (c.get('asset_id') != 'bulk_material_storage_bays' or
        c.get('owner') != 'fuel-market-urban-industrial-follow-on' or
        c.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending') or
        not isinstance(c.get('token'), str) or hashlib.sha256(c['token'].encode()).hexdigest() != '00ad8b3d645d16de086cb476a602cd80608be3d7826430e79c9829926aa8b30a' or
        p.get('asset_id') != c['asset_id'] or p.get('owner') != c['owner'] or
        p.get('claim') != 'ferramentas/bulk_material_storage_bays/ownership.json'):
        raise ValueError('claim/production identity, ownership, status or token invalid')
    return {'asset_id': c['asset_id'], 'owner': c['owner'], 'status': c['status'],
            'production_status': p.get('status'), 'token_present': True}


def audit(path):
    validator = load('bulk_validator', ROOT / 'ferramentas/fuel_station/validate.py')
    tangent = load('bulk_tangent', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')
    garage = load('bulk_garage', ROOT / 'ferramentas/neighborhood_garage_row/audit_export.py')
    r = {'model': str(path), 'claim': ownership(), 'passed': False,
         'sha256': None, 'glb': None, 'tangent': None, 'scene_geometry': None,
         'alpha': None, 'errors': [],
         'limitations': ['Offline audit, not Khronos validation, Godot, rendering or aesthetic approval.',
                         'No model bytes are edited; tangent W repair requires separately proven uniformly reversed handedness.']}
    if not path.is_file():
        r['errors'].append('GLB does not exist'); return r
    r['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    a = validator.Audit(path)
    r['glb'] = a.run()
    if not r['glb']['errors'] and not r['glb']['warnings']:
        try:
            r['tangent'] = tangent.audit_tangent_basis(a)
            r['scene_geometry'] = garage.scene_geometry(a)
            r['alpha'] = garage.material_alpha(a)
            r['errors'].extend(r['alpha']['errors'])
            for mesh in a.doc.get('meshes', []):
                for prim in mesh.get('primitives', []):
                    attrs = prim['attributes']
                    if any(s not in attrs for s in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0')):
                        r['errors'].append('primitive missing required POSITION/NORMAL/TANGENT/TEXCOORD_0')
                    # Derivative checker consumes raw UVs; disallow unnormalized integer interpretation.
                    if 'TEXCOORD_0' in attrs and a.doc['accessors'][attrs['TEXCOORD_0']]['componentType'] != 5126:
                        r['errors'].append('derivative check requires FLOAT TEXCOORD_0')
        except Exception as exc:
            r['errors'].append('additional checks failed: ' + str(exc))
    r['passed'] = bool(not r['glb']['errors'] and not r['glb']['warnings'] and
                       r['tangent'] and r['tangent']['passed'] and not r['errors'])
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', nargs='?', type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        report = audit(args.model.resolve())
    except Exception as exc:
        report = {'passed': False, 'errors': [str(exc)]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'build-audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
