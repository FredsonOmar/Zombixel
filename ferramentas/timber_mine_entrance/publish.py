"""First publication of the verified recovered mine revision; no rebuilds."""
from pathlib import Path
import hashlib,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/timber-mine-entrance'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
def main():
 claim_path=ROOT/'ferramentas/timber_mine_entrance/ownership.json';claim=load(claim_path)
 assert claim['owner']=='fountain-follow-on-mine-entrance' and claim['id']=='timber_mine_entrance'
 candidate=OUT/'recovered_a.glb';h=sha(candidate);assert sha(OUT/'recovered_b.glb')==h
 normal=load(OUT/'recovered-normal-green.json');geom=load(OUT/'recovered-geometry.json');resource=load(OUT/'resource_validation.json');render=load(OUT/'render-report.json')
 assert normal['pass'] and normal['sha256']==h and len(normal['objects'])==30
 assert geom['pass'] and geom['input_sha256']==h
 assert resource['status']=='pass' and resource['target_sha256']==h and not resource['defects']
 assert render['source_sha256']==h and set(render['images'])=={'whole','opposite','top','detail'}
 assert render['script_sha256']==sha(ROOT/'ferramentas/timber_mine_entrance/render.py')
 for name,digest in render['images'].items():
  p=OUT/(name+'.png');assert sha(p)==digest;im=Image.open(p);im.load();assert im.size==(1100,1100)
 sources=load(OUT/'sources.json')
 for source in sources:assert sha(ROOT/source['path'])==source['sha256']
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 inv=resource['inventory'];metadata={'label':claim['label'],'sha256':h,'meshes':inv['mesh_instances'],'triangles':inv['triangles'],'bounds_gltf':[inv['world_bounds_min'],inv['world_bounds_max']],'provenance':{'method':'Original local Mixar/bpy script-authored geometry; recovered source winding correction before export','material_sources':sources,'rock_material':'Existing gravel maps used as an artistic granular mineral approximation, not a scanned rock face'},'scope':'Static short mine-entrance vignette; closed rear. No mining system or traversable gameplay, engine import, collision, LOD or human appearance approval.'}
 model.parent.mkdir(parents=True,exist_ok=True);tmp=model.with_suffix('.glb.pending');tm=meta.with_suffix('.json.pending')
 with tmp.open('xb') as f:f.write(candidate.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(tmp)==h and load(claim_path)==claim
 with tm.open('x',encoding='utf-8') as f:json.dump(metadata,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();tmp.rename(model)
 try:tm.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(tmp)
  raise
 assert sha(model)==h and load(meta)==metadata
 (OUT/'parent-publication.json').write_text(json.dumps({'passed':True,'sha256':h,'model':claim['model'],'meshes':metadata['meshes'],'triangles':metadata['triangles'],'source_audits':['recovered-normal-green.json','recovered-geometry.json','resource_validation.json'],'render':'render-report.json','publication':'Exclusive pending files and first-write rename; not a crash-resistant two-file transaction'},indent=2),encoding='utf-8')
 print('PUBLISHED',claim['model'],h,metadata['meshes'],metadata['triangles'])
if __name__=='__main__':main()
