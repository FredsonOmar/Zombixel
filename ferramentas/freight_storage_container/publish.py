"""First publication of the container, gated by final artifact and render evidence."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/freight-storage-container'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf8'))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def verify(expected):
 claim=load(ROOT/'ferramentas/freight_storage_container/ownership.json')
 assert claim['id']=='freight_storage_container' and claim['owner']=='fountain-follow-on-freight-container'
 a=OUT/'container_a.glb';b=OUT/'container_b.glb'
 assert sha(a)==expected==sha(b)
 repeat=load(OUT/'determinism.json')
 assert repeat['passed'] and repeat['sha256']==expected and repeat['build_exit_codes']==[0,0]
 assert repeat['builds']=={'container_a.glb':expected,'container_b.glb':expected}
 for rel,h in repeat['dependencies'].items():assert sha(ROOT/rel)==h,rel
 resource=module('container_strict_publication',ROOT/'ferramentas/forest_lookout_tower/validate.py').check(a)
 assert resource['status']=='pass' and resource['sha256']==expected and resource['tangent_audit']['passed']
 assert not resource['images'],'Analytic material declaration differs from actual GLB'
 for name in ('geometry-report','joint-report'):
  report=load(OUT/(name+'.json'))
  assert report['passed'] and report['sha256_before']==expected==report['sha256_after']
  assert all(c['detected'] for c in report['negative_controls'])
 geometry=load(OUT/'geometry-report.json')
 assert geometry['rib_seating']['checks']==85 and geometry['rib_seating']['passed']
 faces=module('container_final_faces',ROOT/'ferramentas/freight_storage_container/face_checks.py').inspect(a)
 assert faces['passed'] and faces['sha256']==expected and not faces['same_facing_coplanar_overlaps']
 normal=load(OUT/'normal-report.json');assert normal['pass'] and normal['sha256']==expected
 render=load(OUT/'render-report.json');views={'whole','opposite','top','detail'}
 assert render['source_sha256']==expected and render['script_sha256']==sha(ROOT/'ferramentas/freight_storage_container/render.py')
 assert len(render['images'])==4 and set(render['images'])==views and set(render['view_records'])==views
 for view,h in render['images'].items():
  p=OUT/(view+'.png');assert sha(p)==h
  record=render['view_records'][view];assert record['source_sha256']==expected and record['sha256']==h and record['file']==p.name
  with Image.open(p) as image:image.load();assert image.size==(1100,1100)
 inspection=load(OUT/'visual-inspection.json')
 assert inspection['source_sha256']==expected and inspection['images']==render['images'] and inspection['technical_preview_inspected']
 assert not inspection['human_appearance_approved']
 inventory=module('container_inventory_publication',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inventory['meshes']==resource['meshes']==len(normal['objects'])==78
 assert load(ROOT/'ferramentas/freight_storage_container/ownership.json')==claim
 return claim,a,inventory

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--expected-sha256',required=True);parser.add_argument('--check-only',action='store_true');args=parser.parse_args()
 expected=args.expected_sha256;assert len(expected)==64 and all(c in '0123456789abcdef' for c in expected)
 claim,candidate,inv=verify(expected)
 if args.check_only:print(json.dumps({'passed':True,'sha256':expected,'check_only':True}));return
 model=ROOT/claim['model'];metadata=model.with_suffix('.asset.json')
 assert not model.exists() and not metadata.exists(),'Refusing to overwrite existing delivered revision'
 doc={'id':claim['id'],'label':claim['label'],'sha256':expected,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local Mixar/bpy script-authored geometry','materials':'Three analytic painted-steel/hardware finishes; no image maps or external generation credits'},'scope':claim['scope'],'limitations':['Uniform clean finish and sharp simple hardware; no scan realism claim.','Closed static exterior; no cargo, open state, animation, physics or storage gameplay.','Finite contact/roof/corrugation and coplanar-face tests; no exhaustive interpenetration, engineering or ISO certification.'],'human_appearance_approved':False,'engine_integration':False}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=metadata.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(candidate.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==expected and load(ROOT/'ferramentas/freight_storage_container/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(doc,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not metadata.exists();pending.rename(model)
 try:sidecar.rename(metadata)
 except Exception:
  if sha(model)==expected:model.rename(pending)
  raise
 assert sha(model)==expected and load(metadata)==doc
 result={'passed':True,'sha256':expected,'model':claim['model'],'meshes':inv['meshes'],'triangles':inv['triangles'],'bytes':inv['bytes'],'dimensions_gltf':inv['dimensions'],'publication':'First-write exclusive staging and matching metadata; not a crash-atomic two-file transaction'}
 (OUT/'parent-publication.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
