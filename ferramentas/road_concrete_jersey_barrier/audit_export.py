"""Read-only GLB resource, scene and UV-derivative tangent audit; emits JSON."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def audit(path):
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    try:
        garage = load('jersey_barrier_garage_audit', ROOT / 'ferramentas/neighborhood_garage_row/audit_export.py')
        result = garage.audit(path)
        result['sha256'] = digest
        result['limitations'] = ['Offline resource, tangent and scene bounds audit only; not geometry, render, engine or visual acceptance.']
        return result
    except Exception as exc:
        return {'passed': False, 'sha256': digest, 'error': type(exc).__name__ + ': ' + str(exc)}


def main():
    if len(sys.argv) != 2:
        print(json.dumps({'passed': False, 'sha256': None, 'error': 'usage: audit_export.py path.glb'}))
        return 1
    try:
        report = audit(sys.argv[1])
    except Exception as exc:
        report = {'passed': False, 'sha256': None, 'error': type(exc).__name__ + ': ' + str(exc)}
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
