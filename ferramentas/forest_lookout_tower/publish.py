"""One-shot, exclusive publication after checking ownership and staged evidence."""
from pathlib import Path
import json, hashlib
R=Path(__file__).resolve().parents[2]; O=R/'output/forest-lookout-tower'; T=R/'assets/environment_3d/forest_lookout_tower'
def load(p): return json.loads(p.read_text(encoding='utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
owner=load(R/'ferramentas/forest_lookout_tower/ownership.json'); assert owner['owner']=='fountain-follow-on-forest-lookout' and owner['model']=='assets/environment_3d/forest_lookout_tower/torre_observacao.glb'
c=O/'candidate.glb'; h=sha(c); assert h==sha(O/'candidate2.glb')
res=load(O/'resource-report.json'); geo=load(O/'geometry-report.json'); controls=load(O/'geometry-controls.json'); render=load(O/'render-report.json')
assert res['status']=='pass' and res['sha256']==h and res['tangent_audit']['passed']; assert geo['pass'] and geo['input_sha256']==h; assert controls['pass'] and controls['input_sha256']==h
assert render['source_sha256']==h and render['script_sha256']==sha(R/'ferramentas/forest_lookout_tower/render.py'); assert set(render['images'])=={'entire','opposite','top','detail'}
for n,digest in render['images'].items(): assert sha(O/(n+'.png'))==digest
sources=load(O/'sources.json')
for s in sources: assert sha(R/s['path'])==s['sha256']
assert len(res['source_hashes'])==len(sources)
T.mkdir(parents=True,exist_ok=True); model=T/'torre_observacao.glb'; meta=T/'torre_observacao.asset.json'
assert not model.exists() and not meta.exists(), 'Refusing to overwrite existing publication'
metadata={'label':'Torre de observação florestal','sha256':h,'meshes':res['meshes'],'triangles':res['tangent_audit']['triangles'],'provenance':{'method':'Original local script-authored geometry using Mixar/bpy','sources':sources},'limitations':['Artistic scale; no engineering or safety certification.','Windows are opaque blue-grey analytical glazing, not transmission glass.','Not imported in engine or integrated; human appearance approval pending.']}
with model.open('xb') as f: f.write(c.read_bytes())
with meta.open('x',encoding='utf8') as f: json.dump(metadata,f,indent=2,ensure_ascii=False); f.write('\n')
assert sha(model)==h and load(meta)['sha256']==h
print(json.dumps({'model':str(model),'metadata':str(meta),'sha256':h,'meshes':metadata['meshes'],'triangles':metadata['triangles'],'bounds_min':render['bounds_min'],'bounds_max':render['bounds_max']},indent=2))
