"""Publish the owned candidate only after persisted, hash-linked evidence passes.

Required visual receipt JSON: {"passed": true, "reviewer": "<actual identity>",
"role": "<actual role>", "stage": "offline pixels inspected", "sha256":
"<model hash>", "manifest_sha256": "<manifest hash>", "images": {"hero.png":
"<hash>", "reverse.png": "<hash>", "detail.png": "<hash>"}}.
Audit run receipt is the pipeline receipt (--audit-run same as --repeat),
containing commands.audit.exit_code and audit.path/sha256/passed.
Neither receipt asserts human, parent, or engine acceptance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/industrial-wall-ladder/producer'
TOOLS = ROOT / 'ferramentas/industrial_wall_ladder'
DEST = ROOT / 'assets/environment_3d/industrial_wall_ladder'
OWNER = 'workshop-shed-continuous-wall-ladder'
BUILD_DEPS = ('ferramentas/industrial_wall_ladder/build.py', 'ferramentas/industrial_wall_ladder/ownership.json',
              'ferramentas/workshop_service_batch/build.py', 'ferramentas/build_ak47_classic.py')
AUDIT_DEPS = ('ferramentas/industrial_wall_ladder/audit.py', 'ferramentas/workshop_interior/test_assets.py')
NAMES = {'hero.png', 'reverse.png', 'detail.png'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def identity(path):
    # Handle Windows separators and absolute or root-relative paths identically.
    p = Path(str(path).replace('\\', '/'))
    p = (p if p.is_absolute() else ROOT / p).resolve()
    require(p.is_relative_to(ROOT.resolve()), 'dependency escapes root')
    return os.path.normcase(str(p))


def normalize(mapping, required):
    require(isinstance(mapping, dict), 'dependency mapping missing')
    found = {}
    for name, digest in mapping.items():
        key = identity(name)
        require(isinstance(digest, str) and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'invalid dependency digest')
        require(key not in found or found[key] == digest, 'conflicting dependency aliases')
        found[key] = digest
    missing = {identity(x) for x in required} - set(found)
    require(not missing, 'mandatory dependency missing: ' + ', '.join(sorted(missing)))
    return found


def verify_deps(mapping, required):
    normalized = normalize(mapping, required)  # Check completeness before any file hash.
    for key, digest in normalized.items():
        require(sha(Path(key)) == digest, 'dependency changed: ' + key)
    return normalized


def claim(data):
    require(data.get('asset_id') == 'industrial_wall_ladder' and data.get('owner') == OWNER, 'owner mismatch')


def owned(path, parent):
    p = path.resolve()
    require(p.is_relative_to(parent.resolve()) and p != parent.resolve() and p.is_file(), 'evidence outside owned namespace or missing: ' + str(path))
    return p


def validate(candidate, repeat_path, audit_path, run_path, manifest_path, review_path):
    claim(load(TOOLS / 'ownership.json'))
    a = owned(candidate, OUT / 'builds')
    require(a.name == 'escada_vertical.glb', 'unexpected candidate filename')
    h = sha(a)
    repeat_path = owned(repeat_path, OUT / 'runs')
    rep = load(repeat_path)
    models = rep.get('models')
    require(rep.get('passed') is True and isinstance(models, dict) and len(models) == 2 and all(x == h for x in models.values()), 'repeatability failed')
    for build in models:
        other = owned(Path(build), OUT / 'builds')
        require(other.name == 'escada_vertical.glb' and sha(other) == h, 'rebuild model mismatch')
    commands = rep.get('commands', {})
    for name in ('build-a', 'build-b', 'audit', 'render'):
        run = commands.get(name, {})
        require(type(run.get('exit_code')) is int and run['exit_code'] == 0, 'run failed: ' + name)
        require(sha(owned(repeat_path.parent / (name + '.log'), OUT / 'runs')) == run.get('log_sha256'), 'run log mismatch: ' + name)
    snapshots = rep.get('snapshots')
    require(isinstance(snapshots, list) and len(snapshots) == 3, 'missing dependency snapshots')
    snaps = [verify_deps(snapshot, BUILD_DEPS) for snapshot in snapshots]
    require(snaps[0] == snaps[1] == snaps[2], 'rebuild snapshots differ')
    meta = load(a.with_suffix('.asset.json'))
    require(meta.get('id') == 'industrial_wall_ladder' and meta.get('owner') == OWNER and meta.get('sha256') == h and meta.get('meshes') == 16 and meta.get('triangles') == 192, 'candidate metadata mismatch')
    require(verify_deps(meta.get('dependencies'), BUILD_DEPS) == snaps[0], 'candidate recipe mismatch')
    audit_path = owned(audit_path, OUT / 'audits')
    run_path = owned(run_path, OUT / 'runs')
    aud, run = load(audit_path), load(run_path)
    run_audit = run.get('audit', {})
    require(run_path == repeat_path and run_audit.get('passed') is True and Path(run_audit.get('path', '')).resolve() == audit_path and run_audit.get('sha256') == sha(audit_path) and type(run.get('commands', {}).get('audit', {}).get('exit_code')) is int and run['commands']['audit']['exit_code'] == 0, 'audit run receipt mismatch')
    require(aud.get('passed') is True and aud.get('sha256') == h and aud.get('errors') == [], 'serialized audit failed')
    # Presence is checked before hashing; audit receipt has fixed named helper fields.
    audit_map = {}
    for dep, field in zip(AUDIT_DEPS, ('audit_sha256', 'helper_sha256')):
        if field in aud:
            audit_map[dep] = aud[field]
    verify_deps(audit_map, AUDIT_DEPS)
    controls = aud.get('controls')
    joints = [('Base', 'Painel')] + [('Painel', f'Afastador_{i}_{j}') for i in range(2) for j in range(2)] + [(f'Afastador_{i}_{j}', f'Montante_{i}') for i in range(2) for j in range(2)] + [(f'Montante_{j}', f'Degrau_{i}') for i in range(8) for j in range(2)]
    required_controls = {f'{a}/{b}/{kind}' for a, b in joints for kind in ('remove_support', 'separate', 'penetrate', 'partial', 'remove_triangle_a', 'remove_triangle_b')}
    required_controls |= {'duplicate_box', 'partial_coplanar', 'whole_elevated', 'normal_inverted', 'tangent_length', 'tangent_direction', 'tangent_handedness', 'uv_degenerate'}
    require(isinstance(controls, dict) and required_controls <= controls.keys() and all(v is True for v in controls.values()), 'audit controls incomplete or failed')
    require(aud.get('instances') == 16 and aud.get('pairs_checked') == 120 and isinstance(aud.get('joint_areas'), dict) and len(aud['joint_areas']) == len(joints), 'audit geometry coverage incomplete')
    supplement_path = owned(OUT / 'clearance-supplement/receipt.json', OUT / 'clearance-supplement')
    supplement = load(supplement_path)
    require(supplement.get('passed') is True and supplement.get('sha256') == h and Path(supplement.get('model', '')).resolve() == a, 'clearance model or result mismatch')
    require(supplement.get('supplement_sha256') == sha(OUT / 'clearance-supplement/check_clearance.py') and supplement.get('audit_sha256') == sha(TOOLS / 'audit.py') and supplement.get('helper_sha256') == sha(ROOT / 'ferramentas/workshop_interior/test_assets.py') and supplement.get('prior_report_sha256') == sha(audit_path), 'clearance dependency mismatch')
    checks = ('prior_audit_passed_same_hash', 'model_unchanged_during_run', 'candidate_prism_clear', 'all_negative_controls_detected')
    clearance_controls = ('obstruction_detected', 'obstruction_moved_outside_restores_clearance', 'enclosing_solid_detected_by_containment')
    require(all(supplement.get('checks', {}).get(k) is True for k in checks) and all(supplement.get('controls', {}).get(k) is True for k in clearance_controls), 'clearance checks or controls failed')
    manifest_path = owned(manifest_path, OUT / 'renders')
    review_path = owned(review_path, OUT / 'renders')
    man, review = load(manifest_path), load(review_path)
    require(man.get('sha256') == h and man.get('recipe_sha256') == sha(TOOLS / 'render_staging.py'), 'render model or recipe mismatch')
    model = Path(man.get('model', '')).resolve()
    require(model.is_relative_to(OUT.resolve()) and model.is_file() and sha(model) == h, 'render model missing or mismatch')
    images = man.get('images')
    require(isinstance(images, dict) and set(images) == NAMES, 'render image set incomplete')
    hashes = {}
    for name, info in images.items():
        require(isinstance(info, dict) and info.get('width') == 1100 and info.get('height') == 850 and info.get('alpha_max', 0) > 0 and info.get('rgb_max', 0) - info.get('rgb_min', 0) >= .01, 'render pixel checks failed')
        image = owned(manifest_path.parent / name, OUT / 'renders')
        hashes[name] = sha(image)
        require(hashes[name] == info.get('sha256'), 'render image hash mismatch')
    require(review.get('passed') is True and isinstance(review.get('reviewer'), str) and bool(review['reviewer'].strip()) and isinstance(review.get('role'), str) and bool(review['role'].strip()) and review.get('stage') == 'offline pixels inspected' and review.get('sha256') == h and review.get('manifest_sha256') == sha(manifest_path) and review.get('images') == hashes, 'visual review missing or mismatch')
    claim(load(TOOLS / 'ownership.json'))
    return a, h, meta, audit_path, manifest_path, review_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('candidate', 'repeat', 'audit', 'audit-run', 'manifest', 'review'):
        parser.add_argument('--' + arg, required=True, type=Path)
    args = parser.parse_args()
    a, h, meta, audit_path, manifest_path, review_path = validate(args.candidate, args.repeat, args.audit, args.audit_run, args.manifest, args.review)
    receipt = ROOT / 'output/industrial-wall-ladder/viewer/publication.json'
    require(not DEST.exists() and not receipt.exists(), 'publication destination already exists')
    meta.update({'clearance_supplement_sha256': sha(OUT / 'clearance-supplement/receipt.json'), 'audit_report_sha256': sha(audit_path), 'render_manifest_sha256': sha(manifest_path),
                 'visual_review_receipt_sha256': sha(review_path), 'human_approval': 'pending',
                 'independent_parent_review': 'pending', 'engine_integration': 'pending'})
    data = json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    # Repeat all gates immediately before creating the destination.
    require(validate(args.candidate, args.repeat, args.audit, args.audit_run, args.manifest, args.review)[1] == h, 'evidence changed')
    DEST.mkdir(parents=True, exist_ok=False)
    target, side = DEST / 'escada_vertical.glb', DEST / 'escada_vertical.asset.json'
    with target.open('xb') as f:
        f.write(a.read_bytes())
    with side.open('x', encoding='utf8') as f:
        f.write(data)
    require(sha(target) == h and load(side).get('sha256') == h, 'publication readback failed')
    record = {'passed': True, 'clearance_supplement_path': str((OUT / 'clearance-supplement/receipt.json').resolve()), 'clearance_supplement_sha256': sha(OUT / 'clearance-supplement/receipt.json'), 'sha256': h, 'asset': str(target), 'sidecar_sha256': sha(side),
              'publisher_sha256': sha(Path(__file__)), 'audit_path': str(audit_path), 'audit_sha256': sha(audit_path), 'audit_run_path': str(args.audit_run.resolve()), 'audit_run_sha256': sha(args.audit_run), 'repeat_path': str(args.repeat.resolve()), 'repeat_sha256': sha(args.repeat), 'manifest_path': str(manifest_path), 'manifest_sha256': sha(manifest_path), 'review_path': str(review_path), 'review_sha256': sha(review_path), 'human_approval': 'pending',
              'independent_parent_review': 'pending', 'engine_integration': 'pending'}
    receipt.parent.mkdir(parents=True, exist_ok=True)
    with receipt.open('x', encoding='utf8') as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write('\n')
    require(load(receipt) == record, 'publication receipt readback failed')
    print('published', target, h)


if __name__ == '__main__':
    main()
