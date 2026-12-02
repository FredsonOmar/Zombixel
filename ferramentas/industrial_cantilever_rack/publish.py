"""Publish only this owned asset after checking persisted evidence; no integration."""
import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2]; O=R/'output/industrial-cantilever-rack'; T=R/'ferramentas/industrial_cantilever_rack'; D=R/'assets/environment_3d/industrial_cantilever_rack'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 claim=load(T/'ownership.json');assert claim['asset_id']=='industrial_cantilever_rack' and claim['owner']=='workshop-shed-continuous-cantilever-rack'
 a=O/'rebuilds/build-a/estante_cantilever.glb';b=O/'rebuilds/build-b/estante_cantilever.glb'; h=sha(a);assert sha(b)==h
 rep=load(O/'repeatability.json'); assert rep['passed'] is True and rep['glb_sha256']==[h,h] and len(rep['snapshots'])==3 and rep['snapshots'][0]==rep['snapshots'][1]==rep['snapshots'][2] and all(x['exit']==0 for x in rep['logs'])
 required=['ferramentas/industrial_cantilever_rack/build.py','ferramentas/industrial_cantilever_rack/ownership.json','ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py']; snap={k.replace('\\','/'):v for k,v in rep['snapshots'][0].items()};assert set(required)<=set(snap) and all(sha(R/k)==snap[k] for k in required)
 aud=load(O/'audits/independent-02.json');assert aud['passed'] is True and aud['sha256']==h and aud['audit_sha256']==sha(T/'audit.py') and aud['helper_sha256']==sha(R/'ferramentas/workshop_interior/test_assets.py') and all(aud['controls'].values())
 man=load(O/'renders/review-b/manifest.json');assert man['sha256']==h and man['recipe_sha256']==sha(T/'render_staging.py') and set(man['images'])=={'frente.png','verso.png','detalhe.png'} and all(sha(O/'renders/review-b'/k)==v for k,v in man['images'].items())
 meta=load(a.with_suffix('.asset.json'));assert meta['sha256']==h and meta['meshes']==12 and meta['triangles']==144
 meta['visual_review']='Worker inspected final offline render pixels; independent parent and human aesthetic approval pending.';meta['materials_provenance']='Original analytic scalar PBR; no image maps.';meta['audit_sha256']=sha(O/'audits/independent-02.json');meta['render_manifest_sha256']=sha(O/'renders/review-b/manifest.json')
 target=D/'estante_bracos.glb';side=D/'estante_bracos.asset.json';receipt=O/'publication.json';assert not D.exists() and not receipt.exists()
 D.mkdir(parents=True,exist_ok=False)
 with target.open('xb') as f:f.write(a.read_bytes())
 with side.open('x',encoding='utf8') as f:json.dump(meta,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
 assert sha(target)==h and load(side)['sha256']==h
 with receipt.open('x',encoding='utf8') as f:json.dump({'passed':True,'sha256':h,'asset':str(target),'sidecar_sha256':sha(side),'publisher_sha256':sha(Path(__file__)),'parent_review':'pending','engine_integration':'pending'},f,indent=2);f.write('\n')
 print('published',target,h)
if __name__=='__main__':main()
