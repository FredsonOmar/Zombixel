"""Evidence-gated publisher. --check is read-only; publication requires --publish.

rays-01.json contract: passed=true, exit=0, sha256=model SHA-256,
recipe_sha256=SHA-256 of ferramentas/industrial_spill_containment_bay/rays.py,
helper_sha256=SHA-256 of ferramentas/workshop_interior/test_assets.py, and a
nonempty controls object containing only true values. No substitute report.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

R = Path(__file__).resolve().parents[2]
O = R / 'output/industrial-spill-containment-bay'
T = R / 'ferramentas/industrial_spill_containment_bay'
D = R / 'assets/environment_3d/industrial_spill_containment_bay'
OWNER = 'workshop-shed-continuous-spill-bay'
ASSET = 'industrial_spill_containment_bay'
EXPECTED = '01adb8f272be7a0255750883813f772eca5f4f4f50e2751a67f6c1eef62eff4b'
REQUIRED = ('ferramentas/industrial_spill_containment_bay/build.py',
            'ferramentas/industrial_spill_containment_bay/ownership.json',
            'ferramentas/workshop_service_batch/build.py', 'ferramentas/build_ak47_classic.py')
CONTROLS = {'remove_ledge_0','lower_ledge_0','remove_ledge_1','lower_ledge_1',
            'slat_raised','slat_buried','remove_floor','floor_hole','gap_closed',
            'inspection_strip_blocked','duplicate_box','partial_coplanar','whole_elevated',
            'normal_inverted','tangent_length','tangent_direction','tangent_handedness','uv_degenerate'}

class GateError(ValueError): pass

def require(ok, message):
    if not ok: raise GateError(message)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text(encoding='utf8'))

def normalized(deps):
    require(isinstance(deps, dict) and bool(deps), 'empty recipe')
    result = {}
    for name, value in deps.items():
        p = Path(name.replace('\\', '/'))
        p = (p if p.is_absolute() else R / p).resolve()
        require(p.is_relative_to(R.resolve()), 'dependency outside root')
        key = os.path.normcase(str(p))
        require(key not in result or result[key] == value, 'conflicting dependency aliases')
        result[key] = value
    keys = {os.path.normcase(str((R / x).resolve())) for x in REQUIRED}
    require(keys <= result.keys(), 'missing required recipe dependency')
    for name, value in result.items():
        require(sha(Path(name)) == value, 'dependency hash mismatch: ' + name)
    return result

def checked_controls(obj, required=()):
    require(isinstance(obj, dict) and bool(obj) and set(required) <= obj.keys()
            and all(x is True for x in obj.values()), 'invalid audit controls')

def check():
    claim = load(T / 'ownership.json')
    require(claim.get('asset_id') == ASSET and claim.get('owner') == OWNER, 'owner mismatch')
    a = O / 'rebuilds/build-a/plataforma_contencao.glb'
    b = O / 'rebuilds/build-b/plataforma_contencao.glb'
    h = sha(a)
    require(h == EXPECTED and sha(b) == h, 'candidate hash mismatch')
    rep = load(O / 'repeatability.json')
    require(rep.get('passed') is True and rep.get('glb_sha256') == [h,h], 'repeatability mismatch')
    snapshots = rep.get('snapshots')
    require(isinstance(snapshots, list) and len(snapshots) == 3, 'three snapshots required')
    snaps = [normalized(x) for x in snapshots]
    require(snaps[0] == snaps[1] == snaps[2], 'snapshot mismatch')
    logs = rep.get('logs')
    require(isinstance(logs, list) and len(logs) == 2, 'two rebuild logs required')
    for log, model in zip(logs, (a,b)):
        require(type(log.get('exit')) is int and log['exit'] == 0, 'rebuild exit')
        stdout = json.loads(log['stdout'])
        require(stdout.get('sha256') == h and Path(stdout.get('path','')).resolve() == model.resolve(), 'rebuild stdout mismatch')
        command = log.get('command')
        require(isinstance(command,list) and len(command) >= 3 and Path(command[-2]).resolve() == (T/'build.py').resolve() and Path(command[-1]).resolve() == model.parent.resolve(), 'rebuild command mismatch')
    metas = [load(x.with_suffix('.asset.json')) for x in (a,b)]
    for meta in metas:
        require(meta.get('schema') == 1 and meta.get('id') == ASSET and meta.get('owner') == OWNER and meta.get('sha256') == h and meta.get('meshes') == 19 and meta.get('triangles') == 228, 'source sidecar mismatch')
        require(normalized(meta.get('dependencies')) == snaps[0], 'sidecar recipe mismatch')
    require(metas[0] == metas[1], 'sidecars differ')
    audit_path = O/'audits/independent-01.json'
    aud = load(audit_path)
    require(aud.get('passed') is True and aud.get('errors') == [] and aud.get('sha256') == h and aud.get('audit_sha256') == sha(T/'audit.py') and aud.get('helper_sha256') == sha(R/'ferramentas/workshop_interior/test_assets.py'), 'independent audit mismatch')
    checked_controls(aud.get('controls'), CONTROLS)
    rays_path = O/'audits/ray-supplement-03.json'
    rays = load(rays_path)
    run = load(O/'audits/ray-run-03.json')
    require(run.get('exit') == 0 and run.get('report_sha256') == sha(rays_path), 'rays execution mismatch')
    require(rays.get('passed') is True and rays.get('sample_errors') == [] and len(rays.get('samples',[])) == 60 and all(x.get('passed') is True for x in rays['samples']) and rays.get('sha256') == h and rays.get('supplement_sha256') == sha(T/'ray_supplement.py') and rays.get('audit_sha256') == sha(T/'audit.py') and rays.get('helper_sha256') == sha(R/'ferramentas/workshop_interior/test_assets.py'), 'rays audit mismatch')
    require(set(rays.get('controls',{})) == {'closed_lid','removed_floor','lost_slat_contact_triangle','lost_ledge_contact_triangle'} and all(v.get('passed') is True for v in rays['controls'].values()), 'rays controls mismatch')
    manifest_path = O/'renders/review-a/manifest.json'
    man = load(manifest_path)
    require(man.get('sha256') == h and Path(man.get('model','')).resolve() == a.resolve() and man.get('recipe_sha256') == sha(T/'render_staging.py'), 'render recipe mismatch')
    images = man.get('images')
    require(isinstance(images,dict) and set(images) == {'frente.png','verso.png','detalhe.png'} and all(sha(manifest_path.parent/k) == v for k,v in images.items()), 'render images mismatch')
    require(not D.exists() and not D.is_symlink() and not (O/'publication.json').exists() and not (O/'publication.json').is_symlink(), 'publication destinations not fresh')
    return {'model': a, 'sha256': h, 'meta': metas[0], 'audit': audit_path, 'rays': rays_path, 'manifest': manifest_path}

def publish():
    evidence = check()
    meta = dict(evidence['meta'])
    meta.update({'source_sidecar_sha256': sha(evidence['model'].with_suffix('.asset.json')),
                 'audit_sha256': sha(evidence['audit']), 'rays_sha256': sha(evidence['rays']),
                 'render_manifest_sha256': sha(evidence['manifest']),
                 'visual_review': 'Independent parent review and human aesthetic approval pending.',
                 'materials_provenance': 'Original analytic scalar PBR; no image maps.'})
    D.mkdir(exist_ok=False)
    target = D/'plataforma_contencao.glb'; side = D/'plataforma_contencao.asset.json'
    with target.open('xb') as f: f.write(evidence['model'].read_bytes())
    with side.open('x', encoding='utf8') as f: json.dump(meta,f,indent=2,ensure_ascii=False,allow_nan=False); f.write('\n')
    require(sha(target) == evidence['sha256'] and load(side) == meta, 'publication readback mismatch')
    receipt = {'passed': True, 'sha256': evidence['sha256'], 'asset': str(target),
               'source': str(evidence['model']), 'sidecar_sha256': sha(side),
               'publisher_sha256': sha(Path(__file__)), 'parent_review': 'pending', 'engine_integration': 'pending'}
    with (O/'publication.json').open('x', encoding='utf8') as f: json.dump(receipt,f,indent=2,allow_nan=False); f.write('\n')
    require(load(O/'publication.json') == receipt, 'receipt readback mismatch')
    print('published', target, evidence['sha256'])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='read-only evidence validation')
    group.add_argument('--publish', action='store_true', help='publish to exclusive fresh canonical paths')
    args = parser.parse_args()
    if args.check:
        evidence = check(); print('gates passed', evidence['sha256'])
    else: publish()

if __name__ == '__main__': main()
