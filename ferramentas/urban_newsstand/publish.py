"""Publish the inspected, twice-audited staged GLB; no build or renderer invocation."""
import hashlib,json,os,shutil
from pathlib import Path
import build_all as a
R=a.R;OUT=a.OUT;S=a.S;MODEL=R/'assets/environment_3d/urban_newsstand/quiosque_jornais.glb'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a.claim();audit=json.loads((OUT/'build-audit.json').read_text());render=json.loads((S/'render-manifest.json').read_text());model=S/'build2.glb';h=digest(model)
assert audit['identical'] and all(r['sha256']==h and r['audit']['passed'] for r in audit['results'])
assert render['status']=='complete' and render['model_sha256']==h and len(render['images'])==4
for row in render['images']:assert digest(R/row['file'])==row['sha256']
assert (S/'board.png').is_file();assert a.shared.audit(model)['passed'];a.claim()
MODEL.parent.mkdir(parents=True,exist_ok=True)
if MODEL.exists():
 assert digest(MODEL)=='670a59c7e3ed841844116f3325c8b3266568d2b00a0d415b0f456404f30ed7eb' and digest(OUT/'previous-recess/model.glb')==digest(MODEL),'refusing to replace unexpected asset'
meta=json.loads((S/'build2.asset.json').read_text());meta.update(sha256=h,raw_sha256=audit['results'][1]['raw_sha256'],tangent_correction=audit['results'][1]['repair']['action'])
tmp=MODEL.with_suffix('.glb.candidate');shutil.copyfile(model,tmp);assert digest(tmp)==h;os.replace(tmp,MODEL)
MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert digest(MODEL)==h
print('PUBLISHED',MODEL,h)
