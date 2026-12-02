"""Fail-closed one-shot publication of the reviewed final-gate-v3 candidate."""
import hashlib, json, os, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REV = ROOT / 'output/industrial-cylinder-storage-cage/rebuilds/final-gate-v3'
RENDER = ROOT / 'output/industrial-cylinder-storage-cage/render-final-gate-v3'
CLAIM = ROOT / 'ferramentas/industrial_cylinder_storage_cage/ownership.json'
TARGET = ROOT / 'assets/environment_3d/industrial_cylinder_storage_cage'
REPORT = ROOT / 'output/industrial-cylinder-storage-cage/publication-gate-v1.json'
ID = 'industrial_cylinder_storage_cage'
OWNER = 'workshop-shed-continuous-cylinder-cage'
MODEL_HASH = '2e8ca3157be8950925610efed811fc88896fd035504a883b2d82b097c3feeb26'
REQUIRED = {'ferramentas/industrial_cylinder_storage_cage/'+x for x in ['rebuild_verify.py','build.py','audit.py','geometry.py','render.py','ownership.json']} | {'ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py','ferramentas/workshop_service_batch/audit.py','ferramentas/workshop_interior/test_assets.py'}
BUILD_REQUIRED = {'ferramentas/industrial_cylinder_storage_cage/build.py','ferramentas/industrial_cylinder_storage_cage/ownership.json','ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py'}
VIEWS = {'geral','reverso','cobertura','detalhe_grade','apoio'}

def check(ok, reason):
    if not ok: raise ValueError(reason)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text(encoding='utf-8'))
def ownership(claim):
    check(claim.get('schema') == 1 and claim.get('asset_id') == ID and claim.get('owner') == OWNER, 'foreign or invalid owner')
def dependencies(d, required):
    check(isinstance(d,dict) and required <= set(d), 'missing required dependencies')
    for name, expected in d.items():
        p = (ROOT / name).resolve()
        check(p.is_relative_to(ROOT) and p.is_file() and sha(p) == expected, 'dependency mismatch: '+name)
def preflight():
    check(not TARGET.exists(), 'canonical directory already exists; refusing any overwrite')
    check(not REPORT.exists(), 'report already exists; refusing overwrite')
    check(TARGET.resolve().parent == (ROOT/'assets/environment_3d').resolve(), 'target escapes namespace')

def gate():
    preflight()
    claim = load(CLAIM); ownership(claim)
    # Exercise the same guard on a detached copy, never modifying the real claim.
    fake = dict(claim); fake['owner'] = 'foreign-owner-negative-control'
    try: ownership(fake)
    except ValueError as e: check(str(e) == 'foreign or invalid owner', 'unexpected rejection')
    else: raise ValueError('foreign owner accepted')
    r = load(REV/'receipt.json')
    check(r.get('passed') is True and r.get('model_sha256') == [MODEL_HASH,MODEL_HASH], 'receipt failed or wrong models')
    snapshots = r['snapshots']
    check(snapshots['before'] == snapshots['between'] == snapshots['after'], 'receipt snapshots differ')
    dependencies(snapshots['before'], REQUIRED)
    runs = r['runs']; check(len(runs)==4, 'unexpected run count')
    for i, run in enumerate(runs):
        kind = 'build' if i%2 == 0 else 'audit'; index = i//2+1
        check(run['exit_code']==0 and Path(run['argv'][1]).resolve() == (ROOT/f'ferramentas/industrial_cylinder_storage_cage/{kind}.py').resolve() and Path(run['argv'][2]).resolve() == (REV/str(index)/'cage.glb').resolve(), 'run identity or exit mismatch')
        for key in ('stdout','stderr'): check((REV/run[key]).is_file() and Path(run[key]).name == run[key], 'missing or unsafe log')
    audits=[]
    for i, entry in enumerate(r['audits'],1):
        ap=REV/str(i)/'cage.audit.json'; model=REV/str(i)/'cage.glb'; a=load(ap)
        check(Path(entry['path']).as_posix() == f'{i}/cage.audit.json' and entry['passed'] is True and sha(ap)==entry['sha256'], 'audit receipt mismatch')
        check(sha(model)==MODEL_HASH and a['id']==ID and a['passed'] is True and not a['errors'] and a['sha256']==MODEL_HASH and (ROOT/a['model']).resolve()==model.resolve(), 'audit identity or result mismatch')
        audits.append({'path':str(ap),'sha256':sha(ap),'counts':a['counts'],'limitations':a['limitations'],'legacy_errors':a.get('legacy_errors',[])})
    check(len(audits)==2, 'two audits required')
    source=REV/'1/cage.asset.json'; side=load(source)
    check(side['id']==ID and side['owner']==OWNER and side['sha256']==MODEL_HASH, 'sidecar identity mismatch')
    dependencies(side['dependencies'], BUILD_REQUIRED)
    manifest=load(RENDER/'render-manifest.json')
    check(manifest['model_sha256']==MODEL_HASH and Path(manifest['model']).resolve()==(REV/'1/cage.glb').resolve(), 'render model mismatch')
    check(manifest['render_script_sha256']==sha(ROOT/'ferramentas/industrial_cylinder_storage_cage/render.py'), 'render script changed')
    check(len(manifest['images'])==5 and {x['name'] for x in manifest['images']}==VIEWS, 'missing or duplicate view')
    images=[]
    for entry in manifest['images']:
        name=entry['name']; check(entry['file']==name+'.png','unsafe image name')
        p=RENDER/entry['file']; check(sha(p)==entry['sha256'], 'image hash mismatch: '+name)
        with Image.open(p) as img:
            check(img.format=='PNG','not PNG'); img.load(); rgba=img.convert('RGBA'); hist=rgba.getchannel('A').histogram(); count=sum(hist[1:]); colors=rgba.getcolors(maxcolors=2)
            check(count>0 and count==entry['nontransparent_pixels'] and (colors is None or len(colors)>1), 'empty or occupancy mismatch: '+name)
            images.append({'name':name,'sha256':sha(p),'size':list(img.size),'nontransparent_pixels':count})
    return {'passed':True,'model_sha256':MODEL_HASH,'receipt_sha256':sha(REV/'receipt.json'),'manifest_sha256':sha(RENDER/'render-manifest.json'),'claim_sha256':sha(CLAIM),'dependencies':snapshots['before'],'audits':audits,'images':images,'foreign_owner_control':'rejected using detached in-memory claim','visual_review':'parent reported inspection of all five views; review not independently recorded here','limitations':['No Godot, regression, gameplay, collision or engineering certification']}

def main():
    evidence=gate()
    # Revalidate just before exclusive canonical creation. Existing paths are never replaced.
    check(sha(CLAIM)==evidence['claim_sha256'], 'claim changed during gate')
    preflight(); TARGET.mkdir()
    model=TARGET/'abrigo_cilindros.glb'; side=TARGET/'abrigo_cilindros.asset.json'
    model_bytes=(REV/'1/cage.glb').read_bytes(); side_bytes=(REV/'1/cage.asset.json').read_bytes()
    check(hashlib.sha256(model_bytes).hexdigest()==MODEL_HASH, 'model changed before write')
    for p,b in [(model,model_bytes),(side,side_bytes)]:
        with p.open('xb') as f: f.write(b); f.flush(); os.fsync(f.fileno())
    check(sha(model)==MODEL_HASH and sha(side)==hashlib.sha256(side_bytes).hexdigest() and load(side)['sha256']==sha(model), 'readback mismatch')
    evidence['outputs']=[{'path':str(p),'sha256':sha(p)} for p in (model,side)]
    evidence['publisher_sha256']=sha(Path(__file__))
    with REPORT.open('x',encoding='utf-8') as f: json.dump(evidence,f,indent=2,ensure_ascii=False,allow_nan=False); f.write('\n')
    check(load(REPORT)==evidence, 'report readback mismatch')
    print(json.dumps(evidence,indent=2,ensure_ascii=False))
if __name__=='__main__':
    try: main()
    except Exception as exc: print('PUBLICATION BLOCKED:',exc,file=sys.stderr); sys.exit(1)
