"""Publish the owned candidate only after persisted, hash-linked evidence passes.

Required visual receipt JSON: {"passed": true, "reviewer": "<actual identity>",
"role": "<actual role>", "stage": "offline pixels inspected", "sha256":
"<model hash>", "manifest_sha256": "<manifest hash>", "images": {"hero.png":
"<hash>", "reverse.png": "<hash>", "detail.png": "<hash>"}}.
Audit run receipt JSON: {"exit": 0, "report_sha256": "<report hash>"}.
Neither receipt asserts human, parent, or engine acceptance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/industrial-u-guard'
TOOLS = ROOT / 'ferramentas/industrial_u_guard'
DEST = ROOT / 'assets/environment_3d/industrial_u_guard'
OWNER = 'workshop-shed-continuous-u-guard'
BUILD_DEPS = ('ferramentas/industrial_u_guard/build.py', 'ferramentas/industrial_u_guard/ownership.json',
              'ferramentas/workshop_service_batch/build.py', 'ferramentas/build_ak47_classic.py')
AUDIT_DEPS = ('ferramentas/industrial_u_guard/audit.py', 'ferramentas/workshop_interior/test_assets.py')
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
    require(data.get('asset_id') == 'industrial_u_guard' and data.get('owner') == OWNER, 'owner mismatch')


def owned(path, parent):
    p = path.resolve()
    require(p.is_relative_to(parent.resolve()) and p != parent.resolve() and p.is_file(), 'evidence outside owned namespace or missing: ' + str(path))
    return p


def validate(audit_path, run_path, manifest_path, review_path):
    claim(load(TOOLS / 'ownership.json'))
    a = OUT / 'builds/build03/defensa_u.glb'
    b = OUT / 'builds/build04/defensa_u.glb'
    h = sha(a)
    require(sha(b) == h, 'rebuild model mismatch')
    rep = load(OUT / 'builds/build-repeatability.json')
    require(rep.get('stable') is True and rep.get('identical') is True and rep.get('models') == {'build03': h, 'build04': h}, 'repeatability failed')
    runs = rep.get('runs')
    require(isinstance(runs, list) and len(runs) == 2 and all(type(r.get('exit')) is int and r['exit'] == 0 for r in runs), 'rebuild exits failed')
    snaps = [verify_deps(rep.get(k), BUILD_DEPS) for k in ('before', 'between', 'after')]
    require(snaps[0] == snaps[1] == snaps[2], 'rebuild snapshots differ')
    meta = load(a.with_suffix('.asset.json'))
    require(meta.get('id') == 'industrial_u_guard' and meta.get('owner') == OWNER and meta.get('sha256') == h and meta.get('meshes') == 5 and meta.get('triangles') == 60, 'candidate metadata mismatch')
    require(verify_deps(meta.get('dependencies'), BUILD_DEPS) == snaps[0], 'candidate recipe mismatch')
    audit_path = owned(audit_path, OUT / 'audits')
    run_path = owned(run_path, OUT / 'audits')
    aud, run = load(audit_path), load(run_path)
    require(type(run.get('exit')) is int and run['exit'] == 0 and run.get('report_sha256') == sha(audit_path), 'audit run receipt mismatch')
    require(aud.get('passed') is True and aud.get('sha256') == h and aud.get('errors') == [], 'serialized audit failed')
    # Presence is checked before hashing; audit receipt has fixed named helper fields.
    audit_map = {}
    for dep, field in zip(AUDIT_DEPS, ('audit_sha256', 'helper_sha256')):
        if field in aud:
            audit_map[dep] = aud[field]
    verify_deps(audit_map, AUDIT_DEPS)
    controls = aud.get('controls')
    require(isinstance(controls, dict) and len(controls) >= 25 and all(v is True for v in controls.values()), 'audit controls incomplete or failed')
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
    for arg in ('audit', 'audit-run', 'manifest', 'review'):
        parser.add_argument('--' + arg, required=True, type=Path)
    args = parser.parse_args()
    a, h, meta, audit_path, manifest_path, review_path = validate(args.audit, args.audit_run, args.manifest, args.review)
    receipt = OUT / 'publication.json'
    require(not DEST.exists() and not receipt.exists(), 'publication destination already exists')
    meta.update({'audit_report_sha256': sha(audit_path), 'render_manifest_sha256': sha(manifest_path),
                 'visual_review_receipt_sha256': sha(review_path), 'human_approval': 'pending',
                 'independent_parent_review': 'pending', 'engine_integration': 'pending'})
    data = json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    # Repeat all gates immediately before creating the destination.
    require(validate(args.audit, args.audit_run, args.manifest, args.review)[1] == h, 'evidence changed')
    DEST.mkdir(parents=True, exist_ok=False)
    target, side = DEST / 'defensa_u.glb', DEST / 'defensa_u.asset.json'
    with target.open('xb') as f:
        f.write(a.read_bytes())
    with side.open('x', encoding='utf8') as f:
        f.write(data)
    require(sha(target) == h and load(side).get('sha256') == h, 'publication readback failed')
    record = {'passed': True, 'sha256': h, 'asset': str(target), 'sidecar_sha256': sha(side),
              'publisher_sha256': sha(Path(__file__)), 'human_approval': 'pending',
              'independent_parent_review': 'pending', 'engine_integration': 'pending'}
    with receipt.open('x', encoding='utf8') as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write('\n')
    require(load(receipt) == record, 'publication receipt readback failed')
    print('published', target, h)


if __name__ == '__main__':
    main()
