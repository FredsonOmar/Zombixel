"""Read-only staged GLB audit. python -B ferramentas/truck_weighbridge/audit_export.py [model.glb]
Prints JSON; does not build, repair, or write a report. Requires numpy and Pillow.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/truck-weighbridge/staging/final-b.glb'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def audit(path):
    # These modules define read-only validators; none imports the builder.
    val = load('weighbridge_validator', ROOT/'ferramentas/fuel_station/validate.py')
    tangent = load('weighbridge_tangent', ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
    garage = load('weighbridge_garage', ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    result = {'model': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'passed': False, 'errors': [], 'limitations': ['Offline audit; not Khronos validation, engine import, render, or engineering approval.']}
    a = val.Audit(path)
    result['glb'] = a.run()
    if not result['glb']['errors']:
        result['tangent'] = tangent.audit_tangent_basis(a)
        result['scene_geometry'] = garage.scene_geometry(a)
        result['alpha'] = garage.material_alpha(a)
        result['errors'].extend(result['alpha']['errors'])
        for mesh in a.doc.get('meshes', []):
            for prim in mesh.get('primitives', []):
                attrs = prim.get('attributes', {})
                for attr in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0'):
                    if attr not in attrs: result['errors'].append('missing '+attr)
                if 'TEXCOORD_0' in attrs and a.doc['accessors'][attrs['TEXCOORD_0']]['componentType'] != 5126:
                    result['errors'].append('UV derivative check requires FLOAT TEXCOORD_0')
    result['passed'] = bool(not result['glb']['errors'] and not result['glb']['warnings'] and not result['errors'] and result.get('tangent', {}).get('passed'))
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model', nargs='?', type=Path, default=DEFAULT)
    args = p.parse_args()
    try: report = audit(args.model.resolve())
    except Exception as exc: report = {'model': str(args.model), 'passed': False, 'errors': [str(exc)]}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['passed'] else 1

if __name__ == '__main__': sys.exit(main())
