"""Publish one inspected gabion staging revision; never generate or overwrite models."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/gabion-retaining-wall'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def verify(h):
 claim=load(ROOT/'ferramentas/gabion_retaining_wall/ownership.json')
 assert claim['id']=='gabion_retaining_wall' and claim['owner']=='fountain-follow-on-gabion-wall'
 a=OUT/'wall_a.glb';assert sha(a)==h==sha(OUT/'wall_b.glb')
 repeat=load(OUT/'determinism.json');assert repeat['passed'] and repeat['sha256']==h and repeat['build_exit_codes']==[0,0]
 assert repeat['builds']=={'wall_a.glb':h,'wall_b.glb':h}
 for rel,digest in repeat['dependencies'].items():assert sha(ROOT/rel)==digest,rel
 strict=module('gabion_strict_publication',ROOT/'ferramentas/forest_lookout_tower/validate.py').check(a)
 assert strict['status']=='pass' and strict['sha256']==h and not strict['images']
 # Analytic materials have no normal-map tangent consumer. Zero corners checked
 # is explicit; never use the tangent sub-counter as the model triangle count.
 normal=load(OUT/'normal-report.json');geometry=load(OUT/'geometry-report.json');faces=load(OUT/'face-report.json')
 assert normal['pass'] and normal['sha256']==h
 assert geometry['passed'] and geometry['sha256']==h and all(geometry['negative_controls'].values())
 assert geometry['geometry_script_sha256']==sha(ROOT/'ferramentas/gabion_retaining_wall/geometry.py')
 assert faces['passed'] and faces['sha256']==h and not faces['same_facing_coplanar_overlaps'] and faces['duplicate_negative_control_rejected']
 assert faces['observer_sha256']==sha(ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py')
 views={'whole','opposite','top','detail'};render=load(OUT/'render-report.json')
 assert render['source_sha256']==h and render['script_sha256']==sha(ROOT/'ferramentas/gabion_retaining_wall/render.py')
 assert len(render['images'])==4 and set(render['images'])==views and set(render['view_records'])==views
 for view,digest in render['images'].items():
  p=OUT/(view+'.png');assert sha(p)==digest
  r=render['view_records'][view];assert r['sha256']==digest and r['source_sha256']==h and r['file']==p.name
  with Image.open(p) as im:im.load();assert im.size==(1100,1100)
 visual=load(OUT/'visual-inspection.json');assert visual['technical_preview_inspected'] and visual['source_sha256']==h and visual['images']==render['images'] and not visual['human_appearance_approved']
 inv=module('gabion_independent_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==strict['meshes']==len(normal['objects'])
 assert inv['triangles']==sum(o['triangles'] for o in normal['objects'])
 assert len([c for c in geometry['checks'] if c['check']=='stone_seated'])==96
 assert load(ROOT/'ferramentas/gabion_retaining_wall/ownership.json')==claim
 return claim,a,inv

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-sha256',required=True);p.add_argument('--check-only',action='store_true');args=p.parse_args();h=args.expected_sha256
 assert len(h)==64 and all(c in '0123456789abcdef' for c in h);claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 doc={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local script-authored Mixar/bpy geometry','materials':'Analytic metal and six mineral-like colors, no image maps, no normal maps, no tangent basis required or verified'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Regular column-like rock arrangement and open voids remain an artistic approximation.','Wire crossings/base anchors intentionally intersect as cosmetic welds; contact graph is not a zero-interpenetration or structural claim.','Finite support, containment and local cage-only gap sampling; rock fill excluded only from explicitly scoped wire-opening tests.','No terrain, gravity simulation, geotechnical specification, collision/LOD or gameplay integration.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/gabion_retaining_wall/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(doc,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and load(meta)==doc
 result={'passed':True,'model':claim['model'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bytes':inv['bytes'],'dimensions_gltf':inv['dimensions'],'publication':'Exclusive first publication with rollback on exception; not a crash-atomic two-file transaction'}
 (OUT/'parent-publication.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
