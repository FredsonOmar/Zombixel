"""Publish only hash-bound audited, visually inspected staging generation."""
import hashlib,json,os,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2]; S=R/'output/concrete-box-culvert/staging'; T=R/'assets/environment_3d/concrete_box_culvert/bueiro_concreto.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
c=json.loads((Path(__file__).parent/'ownership.json').read_text());assert (c['asset_id'],c['owner'],c['token'],c['status'])==('concrete_box_culvert','fuel-market-continuous-urban-industrial','ada17c90498d4649b03b0e45f3e2d843','reserved')
a=json.loads((S/'final-a.audit.json').read_text());b=json.loads((S/'final-b.audit.json').read_text());h=sha(S/'final-b.glb')
assert sha(S/'final-a.glb')==h==a['fixed_sha256']==b['fixed_sha256'] and a['raw_sha256']==b['raw_sha256']
assert all(x['fixed_audit']['status']=='passed' and x['fixed_tangent']['passed'] for x in (a,b))
r=json.loads((S/'render-manifest.json').read_text());assert r['model_sha256']==h and len(r['images'])==4
for i in r['images']:assert sha(R/i['file'])==i['sha256']
assert (S/'board.png').is_file() and (S/'geometry-a.json').is_file() and (S/'geometry-b.json').is_file()
T.parent.mkdir(parents=True,exist_ok=True);assert not T.exists(),'Refuse overwrite existing asset'
meta=json.loads((S/'new-b.asset.json').read_text());meta.update(status='Published; visual approval and gameplay integration pending',sha256=h,raw_sha256=a['raw_sha256'],meshes=b['fixed_audit']['statistics']['meshes'],triangles=b['fixed_audit']['statistics']['triangles'],tangent_correction='uniformly inverted exported W corrected after measured proof',render_manifest='output/concrete-box-culvert/staging/render-manifest.json',geometry_report='output/concrete-box-culvert/staging/geometry-b.json',board='output/concrete-box-culvert/staging/board.png')
tmp=T.with_suffix('.glb.candidate');shutil.copyfile(S/'final-b.glb',tmp);assert sha(tmp)==h;os.replace(tmp,T);T.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');assert sha(T)==h
print('PUBLISHED',str(T),h)
