"""Verify candidate against two independently launched fresh pipeline builds.

Requires candidate.asset.json with recipe_hashes/dependency_hashes and a staging
build_all.py supporting --output. Never publishes or runs Godot.
"""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = (ROOT / 'output/street-double-parking-meter').resolve()
STAGING = OUT / 'staging'
RECIPE = {'build.py', 'build_all.py', 'audit_export.py', 'test_geometry.py'}
DEPENDENCIES = {'ferramentas/street_double_parking_meter/geometry_acceptance.py', 'ferramentas/public_outdoor_shower/test_geometry.py', 'ferramentas/playground_stepping_pods/test_geometry.py', 'ferramentas/roadside_return_point/audit.py', 'ferramentas/plaza_clock_tower/roof_check.py', 'ferramentas/park_drinking_fountain/validate_supports.py', 'ferramentas/hospital_laboratory/audit.py'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def owned(p):
    p = Path(p).resolve()
    if p == OUT or not p.is_relative_to(OUT):
        raise ValueError('path outside owned output')
    return p


def check_hashes(meta):
    for field, required, base in (('recipe_hashes', RECIPE, HERE),
                                   ('dependency_hashes', DEPENDENCIES, ROOT)):
        values = meta.get(field)
        if not isinstance(values, dict) or not required.issubset(values):
            raise ValueError('missing required ' + field)
        for name, digest in values.items():
            path = (base / name).resolve()
            if not path.is_relative_to(base.resolve()) or not path.is_file() or sha(path) != digest:
                raise ValueError('hash mismatch: ' + name)


def reject(fn):
    try:
        fn()
    except (ValueError, RuntimeError, FileNotFoundError):
        return
    raise AssertionError('guard accepted invalid input')


def guard_controls(meta):
    for field, required in (('recipe_hashes', RECIPE), ('dependency_hashes', DEPENDENCIES)):
        reject(lambda: check_hashes({**meta, field: {}}))
        for name in required:
            reject(lambda: check_hashes({**meta, field: {k: v for k, v in meta[field].items() if k != name}}))
            reject(lambda: check_hashes({**meta, field: {**meta[field], name: 'invalid'}}))
    spec = importlib.util.spec_from_file_location('planter_direct_builder', HERE/'build.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from unittest.mock import patch
    a, p = [json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')]
    original = Path.read_text
    def case(claim, production, valid):
        def fake(path, *args, **kwargs):
            if path == HERE/'ownership.json': return json.dumps(claim)
            if path == HERE/'production.json': return json.dumps(production)
            return original(path, *args, **kwargs)
        with patch.object(Path, 'read_text', fake):
            if valid: mod.claim()
            else: reject(mod.claim)
    for status in ('reserved', 'published_for_visual_review_not_engine_integrated'):
        case({**a, 'status': status}, p, True)
    for key, value in (('asset_id', 'foreign'), ('owner', 'foreign'), ('token', 'foreign'), ('status', 'released')):
        case({**a, key: value}, p, False)
    for key in ('asset_id', 'owner', 'claim_token'):
        case(a, {**p, key: 'foreign'}, False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('model', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    model, report = owned(args.model), owned(args.report)
    if report == model or report.exists() or report.suffix != '.json':
        raise ValueError('report must be a fresh JSON file distinct from model')
    result = {'passed': False, 'status': 'FAIL', 'model': str(model)}
    try:
        if model.name != 'corrected.glb' or not model.is_file():
            raise ValueError('expected existing staged corrected.glb')
        digest = sha(model)
        meta = json.loads((model.parent/'candidate.asset.json').read_text(encoding='utf8'))
        if meta.get('sha256') != digest: raise ValueError('candidate hash mismatch')
        check_hashes(meta)
        guard_controls(meta)
        spec = importlib.util.spec_from_file_location('planter_correction', HERE/'audit_export.py')
        correction = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(correction)
        raw = (model.parent/'raw.glb').read_bytes()
        raw_audit = json.loads((model.parent/'raw-audit.json').read_text(encoding='utf8'))
        final_audit = json.loads((model.parent/'corrected-audit.json').read_text(encoding='utf8'))
        fixed, state = correction.correct_bytes(raw, raw_audit)
        if state != 'corrected' or fixed != model.read_bytes(): raise ValueError('raw correction mismatch')
        fixed_again, state = correction.correct_bytes(fixed, final_audit)
        if state != 'already_correct' or fixed_again != fixed: raise ValueError('correction not idempotent')
        reject(lambda: correction.correct_bytes(raw, {**raw_audit, 'sha256': 'bad'}))
        import copy
        mixed = copy.deepcopy(raw_audit)
        mixed['primitives'][0]['tangent_basis']['handedness_mismatch_samples'] = 0
        reject(lambda: correction.correct_bytes(raw, mixed))
        runs = []
        run_id = uuid.uuid4().hex
        for index in range(2):
            check_hashes(meta)
            target = STAGING / ('repeatability-' + run_id + '-' + str(index))
            if target.exists(): raise FileExistsError(str(target))
            cmd = [sys.executable, str(HERE/'build_all.py'), '--output', str(target)]
            proc = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            log = owned(OUT / ('repeatability-' + run_id + '-' + str(index) + '.log'))
            log.write_bytes(proc.stdout)
            run = {'command': cmd, 'exit_code': proc.returncode, 'directory': str(target), 'log': str(log), 'log_sha256': sha(log)}
            runs.append(run)
            result['runs'] = runs
            if proc.returncode: raise RuntimeError('fresh build failed: ' + str(log))
            built = target/'corrected.glb'
            info = json.loads((target/'candidate.asset.json').read_text(encoding='utf8'))
            check_hashes(info)
            run['sha256'] = sha(built)
            if info.get('sha256') != run['sha256'] or run['sha256'] != digest:
                raise ValueError('fresh build does not match candidate')
            if any(info[k] != meta[k] for k in ('recipe_hashes', 'dependency_hashes')):
                raise ValueError('build dependencies changed')
            check_hashes(meta)
        if sha(model) != digest: raise ValueError('candidate changed')
        result.update(passed=True, status='PASS', sha256=digest,
                      recipe_hashes=meta['recipe_hashes'], dependency_hashes=meta['dependency_hashes'],
                      verification_script_sha256=sha(__file__), guard_controls_passed=True,
                      correction_controls_passed=True, two_fresh_build_hashes=[run['sha256'] for run in runs])
    except Exception as exc:
        result['error'] = str(exc)
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print(result['status'], result.get('error', ''))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
