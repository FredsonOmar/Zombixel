"""Verify and first-publish a hash-bound static booth, never rebuild geometry."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/neighborhood-refuse-enclosure'
BUILD_DEPS={'ferramentas/neighborhood_refuse_enclosure/build.py'}
ACCEPTANCE_DEPS={'ferramentas/neighborhood_refuse_enclosure/geometry.py','ferramentas/urban_phone_booth/face_checks.py','ferramentas/freight_storage_container/face_checks.py','ferramentas/forest_lookout_tower/validate.py','ferramentas/bulk_material_storage_bays/test_joints.py','ferramentas/timber_mine_entrance/normal_audit.py'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def recipe(repeat,h):
 assert repeat['passed'] and repeat['sha256']==h
 assert repeat['builds']=={'refuse_a.glb':h,'refuse_b.glb':h}
 assert set(repeat['dependencies'])==BUILD_DEPS,'Missing or unknown build dependency identities'
 for rel,d in repeat['dependencies'].items():assert sha(ROOT/rel)==d,rel
 evidence_path=(ROOT/repeat['evidence']).resolve();assert evidence_path.is_relative_to((OUT/'staging').resolve())
 evidence=load(evidence_path);assert len(evidence)==2
 assert [r['name'] for r in evidence]==['refuse_a.glb','refuse_b.glb']
 for r in evidence:
  assert r['returncode']==0 and r['sha256']==h
  assert r['builder_before']==r['builder_after']==repeat['dependencies']['ferramentas/neighborhood_refuse_enclosure/build.py']

def verify(h):
 claim=load(ROOT/'ferramentas/neighborhood_refuse_enclosure/ownership.json');assert claim['id']=='neighborhood_refuse_enclosure' and claim['owner']=='fountain-follow-on-refuse-enclosure'
 repeat=load(OUT/'determinism.json');recipe(repeat,h)
 malformed=copy.deepcopy(repeat);malformed['dependencies']={}
 try:recipe(malformed,h)
 except AssertionError:pass
 else:raise AssertionError('Empty recipe negative control accepted')
 a=OUT/'refuse_a.glb';assert sha(a)==h==sha(OUT/'refuse_b.glb')
 resources=module('booth_publication_resources',ROOT/'ferramentas/forest_lookout_tower/validate.py');res=resources.check(a)
 assert res['status']=='pass' and res['sha256']==h and not res['images']
 normal=load(OUT/'normal-report.json');geo=load(OUT/'geometry-report.json')
 assert normal['pass'] and normal['sha256']==h and geo['passed'] and geo['sha256']==h
 assert len(geo['functional_negative_controls'])==9 and all(c['detected'] for c in geo['functional_negative_controls'].values())
 assert len(geo['functional_checks'])==86 and all(geo['functional_checks'].values())
 assert geo['geometry_script_sha256']==sha(ROOT/'ferramentas/neighborhood_refuse_enclosure/geometry.py')
 assert not geo['unexpected_coplanar_pairs'] and not geo['positive_volume_box_pairs'] and not geo['missing_support_edges']
 assert all(geo['pair_negative_controls'].values()) and len(geo['box_components_proved'])==34
 receipt=load(OUT/'acceptance-dependencies.json');assert set(receipt)==ACCEPTANCE_DEPS
 for rel,d in receipt.items():assert sha(ROOT/rel)==d,rel
 render=load(OUT/'render-report.json');views={'whole','opposite','top','detail'}
 assert render['source_sha256']==h and render['script_sha256']==sha(ROOT/'ferramentas/neighborhood_refuse_enclosure/render.py')
 assert len(render['images'])==4 and set(render['images'])==views and set(render['view_records'])==views
 for view,digest in render['images'].items():
  p=OUT/(view+'.png');assert sha(p)==digest
  r=render['view_records'][view];assert r['source_sha256']==h and r['sha256']==digest and r['file']==p.name
  with Image.open(p) as im:im.load();assert im.size==(1100,1100)
 visual=load(OUT/'visual-inspection.json');assert visual['source_sha256']==h and visual['images']==render['images'] and visual['technical_preview_inspected'] and not visual['human_appearance_approved']
 inv=module('booth_publication_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==res['meshes']==len(normal['objects'])==34 and inv['triangles']==sum(o['triangles'] for o in normal['objects'])
 assert load(ROOT/'ferramentas/neighborhood_refuse_enclosure/ownership.json')==claim
 return claim,a,inv

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-sha256',required=True);p.add_argument('--check-only',action='store_true');args=p.parse_args();h=args.expected_sha256;assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
 claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True,'empty_recipe_rejected':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 record={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local Mixar/bpy script-authored geometry','materials':'Ten analytic finishes, no image or normal maps, zero tangent corners checked'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Uniform untextured surfaces and box-shaped closed bins; stylized low-poly, not photorealistic.','No opening, functional collection, interior cavity, physics, collision, LOD, animation or gameplay.','Finite contacts, ground datum and corridor samples are not continuous navigation, sanitation or engineering certification.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/neighborhood_refuse_enclosure/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and load(meta)==record
 r={'passed':True,'model':claim['model'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bytes':inv['bytes'],'dimensions_gltf':inv['dimensions'],'publication':'Exclusive first-write files; rollback on exception, not crash-atomic two-file commit'}
 (OUT/'parent-publication.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2))
if __name__=='__main__':main()