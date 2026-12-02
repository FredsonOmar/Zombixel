"""Rebuild twice in staging and verify recipe and correction controls."""
import argparse
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
import uuid
from pathlib import Path

R = Path(__file__).resolve().parents[2]
T = Path(__file__).resolve().parent
O = R/'output/public-outdoor-shower/resource-worker'
RECIPE = {'build.py', 'build_all.py', 'audit_export.py', 'test_geometry.py'}
DEPENDENCIES = {'ferramentas/roadside_return_point/audit.py', 'ferramentas/hospital_laboratory/audit.py', 'ferramentas/plaza_clock_tower/roof_check.py', 'ferramentas/park_drinking_fountain/validate_supports.py', 'ferramentas/playground_stepping_pods/test_geometry.py'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_hashes(metadata):
    recipe, dependencies = metadata['recipe_hashes'], metadata['dependency_hashes']
    if not RECIPE.issubset(recipe) or not DEPENDENCIES.issubset(dependencies):
        raise ValueError('required recipe or helper hashes missing')
    for name, digest in recipe.items():
        path = (T/name).resolve()
        if not path.is_relative_to(T.resolve()) or sha(path) != digest:
            raise ValueError('recipe mismatch: '+name)
    for name, digest in dependencies.items():
        path = (R/name).resolve()
        if not path.is_relative_to(R.resolve()) or sha(path) != digest:
            raise ValueError('dependency mismatch: '+name)


def reject(fn):
    try:
        fn()
    except (ValueError, RuntimeError):
        return
    raise AssertionError('invalid input accepted')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('model', type=Path)
    p.add_argument('--report', type=Path, required=True)
    args = p.parse_args()
    result = {'status': 'FAIL', 'passed': False, 'asset': str(args.model), 'sha256': None}
    try:
        if args.model.name != 'corrected.glb' or not args.model.resolve().is_relative_to((R/'output/public-outdoor-shower').resolve()):
            raise ValueError('repeatability requires staging corrected.glb')
        if (not args.report.resolve().is_relative_to(O.resolve()) and args.report.resolve() != (O.parent/'repeatability.json').resolve()) or args.report.resolve() == args.model.resolve():
            raise ValueError('report must be in owned staging and not overwrite a model')
        original_hash = sha(args.model)
        result['sha256'] = original_hash
        metadata = json.loads((args.model.parent/'candidate.asset.json').read_text(encoding='utf8'))
        if metadata.get('sha256') != original_hash:
            raise ValueError('candidate metadata hash mismatch')
        check_hashes(metadata)
        recipe, dependencies = metadata['recipe_hashes'], metadata['dependency_hashes']
        reject(lambda: check_hashes({**metadata, 'recipe_hashes': {}}))
        reject(lambda: check_hashes({**metadata, 'dependency_hashes': {}}))
        for missing in DEPENDENCIES:
            reject(lambda: check_hashes({**metadata, 'dependency_hashes': {k:v for k,v in dependencies.items() if k != missing}}))
        reject(lambda: check_hashes({**metadata, 'recipe_hashes': {**recipe, 'build.py': 'invalid'}}))
        reject(lambda: check_hashes({**metadata, 'dependency_hashes': {**dependencies, sorted(DEPENDENCIES)[0]: 'invalid'}}))
        hashes = []
        build_dirs = []
        run_id = uuid.uuid4().hex
        for i in range(2):
            check_hashes(metadata)
            target = O/f'repeatability-{run_id}-{i}'
            completed = subprocess.run([sys.executable, str(T/'build_all.py'), '--output', str(target)], cwd=R, capture_output=True, text=True)
            if completed.returncode:
                raise RuntimeError('fresh build failed: '+completed.stdout+completed.stderr)
            build_dirs.append(str(target))
            current = json.loads((target/'candidate.asset.json').read_text(encoding='utf8'))
            check_hashes(current)
            digest = sha(target/'corrected.glb')
            if current.get('sha256') != digest or current['recipe_hashes'] != recipe or current['dependency_hashes'] != dependencies:
                raise ValueError('build metadata or recipe changed')
            hashes.append(digest)
            check_hashes(metadata)
        if hashes != [original_hash, original_hash]:
            raise ValueError('fresh builds differ from candidate: '+str(hashes))
        owner = load('stepping_pods_owner_controls', T/'build_all.py')
        claim = json.loads((T/'ownership.json').read_text(encoding='utf8'))
        production = json.loads((T/'production.json').read_text(encoding='utf8'))
        for status in ('reserved', 'published_for_visual_review_not_engine_integrated'):
            owner.claim_data({**claim, 'status': status}, production)
        for key, value in (('asset_id', 'foreign'), ('owner', 'foreign'), ('token', 'foreign'), ('status', 'released')):
            reject(lambda: owner.claim_data({**claim, key: value}, production))
        for key, value in (('asset_id', 'foreign'), ('owner', 'foreign'), ('claim_token', 'foreign')):
            reject(lambda: owner.claim_data(claim, {**production, key: value}))
        # Exercise the direct builder's own claim, independently of the pipeline.
        from unittest.mock import patch
        direct = load('shower_direct_owner', T/'build.py')
        original_read = Path.read_text
        def direct_case(a, p, valid):
            def fake(path, *args, **kwargs):
                if path == T/'ownership.json': return json.dumps(a)
                if path == T/'production.json': return json.dumps(p)
                return original_read(path, *args, **kwargs)
            with patch.object(Path, 'read_text', fake):
                if valid: direct.claim()
                else: reject(direct.claim)
        for status in ('reserved', 'published_for_visual_review_not_engine_integrated'):
            direct_case({**claim, 'status': status}, production, True)
        for key, value in (('asset_id','foreign'), ('owner','foreign'), ('token','foreign'), ('status','released')):
            direct_case({**claim,key:value}, production, False)
        for key, value in (('asset_id','foreign'), ('owner','foreign'), ('claim_token','foreign')):
            direct_case(claim, {**production,key:value}, False)
        correction = load('stepping_pods_correction', T/'audit_export.py')
        raw, final = (args.model.parent/'raw.glb').read_bytes(), args.model.read_bytes()
        rr = json.loads((args.model.parent/'raw-audit.json').read_text(encoding='utf8'))
        fr = json.loads((args.model.parent/'corrected-audit.json').read_text(encoding='utf8'))
        corrected, action = correction.correct_bytes(raw, rr)
        if corrected != final or action not in ('corrected', 'already_correct') or correction.correct_bytes(final, fr) != (final, 'already_correct'):
            raise ValueError('correction or idempotence mismatch')
        reject(lambda: correction.correct_bytes(raw, {**rr, 'sha256': 'invalid'}))
        if action == 'corrected':
            mixed = copy.deepcopy(rr)
            mixed['primitives'][0]['tangent_basis']['handedness_mismatch_samples'] = 0
            reject(lambda: correction.correct_bytes(raw, mixed))
        else:
            # Change the measured basis and status so the correction guard must inspect it.
            mixed = copy.deepcopy(rr)
            mixed['status'] = 'WARN'
            mixed['warnings'] = [f"mesh {x['mesh']} primitive {x['primitive']}: tangent/UV basis discrepancies; see tangent_basis" for x in mixed['primitives']]
            reject(lambda: correction.correct_bytes(raw, mixed))
        result.update(status='PASS', passed=True, two_fresh_build_hashes=hashes, fresh_build_directories=build_dirs, recipe_hashes=recipe, dependency_hashes=dependencies, verification_script_sha256=sha(Path(__file__)), correction_action=action, correction_idempotent=True, mixed_basis_rejected=True, mismatched_report_rejected=True, claim_reserved_published_foreign_released_controls=True, direct_builder_claim_controls=True, each_required_dependency_omission_rejected=True, empty_recipe_rejected=True, empty_dependency_rejected=True, altered_recipe_and_dependency_hashes_rejected=True)
    except Exception as exc:
        result['error'] = str(exc)
    try:
        if (not args.report.resolve().is_relative_to(O.resolve()) and args.report.resolve() != (O.parent/'repeatability.json').resolve()) or args.report.resolve() == args.model.resolve():
            raise ValueError('unsafe report path')
        args.report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    except Exception as exc:
        print('Could not write report:', exc, file=sys.stderr)
        return 1
    print(result['status'], result.get('sha256'), result.get('error', ''))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
