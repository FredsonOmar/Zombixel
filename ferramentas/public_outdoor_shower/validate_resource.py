"""Validate the explicit GLB offline; warnings are failures, not engine validation."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('model', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    try:
        digest = hashlib.sha256(args.model.read_bytes()).hexdigest()
        spec = importlib.util.spec_from_file_location('stepping_pods_resource_audit', R/'ferramentas/roadside_return_point/audit.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        result = mod.RoadAudit(args.model).run()
        if result.get('sha256') != digest or hashlib.sha256(args.model.read_bytes()).hexdigest() != digest:
            raise ValueError('model changed during audit')
        result['limitations'] = ['Offline GLB audit only; Godot import and runtime validation not executed (STOP).']
        result['validator_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        result['passed'] = result.get('status') == 'PASS' and result.get('errors') == [] and result.get('warnings') == []
    except Exception as exc:
        result = {'asset': str(args.model), 'sha256': locals().get('digest'), 'status': 'FAIL', 'passed': False, 'errors': [str(exc)], 'warnings': []}
    try:
        if not args.report.resolve().is_relative_to((R/'output/public-outdoor-shower/resource-worker').resolve()) and args.report.resolve() != (R/'output/public-outdoor-shower/publication-audit.json').resolve():
                    raise ValueError('report must be in resource-worker or the publication audit path')
        if args.report.resolve() == args.model.resolve():
            raise ValueError('report must not overwrite the model')
        args.report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    except Exception as exc:
        print('Could not write report:', exc, file=sys.stderr)
        return 1
    print(result['status'], result.get('sha256'), 'passed', result['passed'])
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
