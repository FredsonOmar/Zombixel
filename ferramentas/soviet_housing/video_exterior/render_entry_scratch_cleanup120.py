"""Independent fixed-camera before/after entrance inspection; never exports models."""
from pathlib import Path
import hashlib, json, os
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120'
OLD=ROOT/'ferramentas/soviet_housing/video_exterior/render_stair_column_fit120.py'
CLAIM=ROOT/'output/soviet-housing-video-exterior/review-65/stair-column-fit120/render-claim.json'
SOURCE=ROOT/'docs/main/references/soviet-buildings/stair-column-fit120.json'
EXPECTED='04b6df1df184f07391e5454fcc0f0c3278e28e0047e852cd0214a1a8bdf8e32d'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
CASE=os.environ.get('ENTRY_SCRATCH_CASE','before')
assert CASE in ('before','after')
claim=json.loads(CLAIM.read_text(encoding='utf-8'))
assert sha(CLAIM)=='e42505b841489b9cc6c264c47141084cf50157a6cdf0705e0e5af28e44ebabe8'
assert sha(OLD)=='a0d71e58b247fbbb4ac5d33df99f1d88a935cc9f16f1b68760492f356d687387'
source=json.loads(SOURCE.read_text(encoding='utf-8'))
assert source['model_sha256']==EXPECTED and sha(source['model'])==EXPECTED
assert len(claim['protected_models'])==16
checks=list(claim['protected_models'].items())+[(claim['active_choice'],claim['active_choice_sha256']),(claim['refinement_stop_record'],claim['refinement_stop_record_sha256']),(claim['selection_registry'],claim['selection_registry_sha256']),('C:/Projects/regression-automation/state/STOP',claim['central_STOP_sha256'])]
def verify():
    for p,h in checks:
        if sha(p)!=h: raise RuntimeError('Protected input changed: '+p)
verify()
model=Path(source['model']) if CASE=='before' else BASE/'candidate/model.glb'
expected=EXPECTED if CASE=='before' else os.environ.get('ENTRY_SCRATCH_AFTER_SHA256','')
if len(expected)!=64 or any(c not in '0123456789abcdef' for c in expected): raise RuntimeError('after requires lowercase ENTRY_SCRATCH_AFTER_SHA256')
if sha(model)!=expected: raise RuntimeError('model hash mismatch')
claim['model']=str(model);claim['model_sha256']=expected
# Freeze illumination and ground framing to baseline model, irrespective of after bounds.
baseline_manifest=ROOT/'output/soviet-housing-video-exterior/review-65/stair-column-fit120/after/capture-colunas/manifest.json'
baseline=json.loads(baseline_manifest.read_text(encoding='utf-8'))
assert baseline['model_sha256']==EXPECTED
code=OLD.read_text(encoding='utf-8')
def replace(a,b):
    global code
    if code.count(a)!=1: raise RuntimeError('adapter anchor mismatch: '+a[:80])
    code=code.replace(a,b)
start=code.index('ROOT=Path(__file__)');end=code.index('\n\ndef main():')
code=code[:start]+'''VIEWS=('entrada','cantos')
OUT=BASE/CASE

def preflight():
    selected=[v for v in os.environ.get('ENTRY_SCRATCH_VIEWS',','.join(VIEWS)).split(',') if v]
    if not selected or len(selected)!=len(set(selected)) or any(v not in VIEWS for v in selected): raise RuntimeError('Invalid view selection')
    for view in selected:
        if (OUT/('capture-'+view)).exists(): raise RuntimeError('Fresh capture required: '+view)
    verify()
    return claim,selected
''' + code[end:]
# Import counts are measured for candidate, not inherited as an unsupported claim.
replace(";assert len(objects)==claim['model_document_inventory']['meshes'];assert sum(len(obj.data.polygons) for obj in objects)==claim['model_document_inventory']['triangles']", ";assert objects")
replace("center=(lo+hi)*.5;width,depth,height=hi-lo", "blo=Vector(baseline['model_bounds']['min']);bhi=Vector(baseline['model_bounds']['max']);center=(blo+bhi)*.5;width,depth,height=bhi-blo")
replace("lo.z-.03", "blo.z-.03")
replace("viewdefs={'colunas':((7.5,-4.5,1.7),(0,-1,0),(1280,1100),5.2),'encontro':((7.5,-5.1,.65),(.12,-1,.14),(1200,850),4.4)}", "viewdefs={'entrada':((7.5,-4.5,1.72),(0,-1,0),(2000,2000),4.3),'cantos':((7.5,-4.5,3.04),(0,-1,0),(2400,1200),2.35)}")
replace("'claim_sha256':sha(BASE/'render-claim.json')", "'claim_sha256':sha(CLAIM),'baseline_manifest_sha256':sha(baseline_manifest),'core_sha256':sha(OLD),'case':CASE,'ortho_scale':scale,'protected_model_count':len(claim['protected_models'])")
replace("assert sha(claim['active_choice'])==claim['active_choice_sha256'];assert sha(claim['refinement_stop_record'])==claim['refinement_stop_record_sha256'];print", "verify();assert sha(model)==expected;print")
exec(compile(code,str(OLD),'exec'),globals())
