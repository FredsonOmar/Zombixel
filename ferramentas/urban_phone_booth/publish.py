"""Verify and first-publish a hash-bound static booth, never rebuild geometry."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/urban-phone-booth'
BUILD_DEPS={'ferramentas/urban_phone_booth/build.py'}
ACCEPTANCE_DEPS={'ferramentas/urban_phone_booth/geometry.py','ferramentas/urban_phone_booth/face_checks.py','ferramentas/freight_storage_container/face_checks.py','ferramentas/forest_lookout_tower/validate.py','ferramentas/bulk_material_storage_bays/test_joints.py','ferramentas/timber_mine_entrance/normal_audit.py'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def recipe(repeat,h):
 assert repeat['passed'] and repeat['sha256']==h and repeat['build_exit_codes']==[0,0]
 assert repeat['builds']=={'booth_a.glb':h,'booth_b.glb':h}
 assert set(repeat['dependencies'])==BUILD_DEPS,'Missing or unknown build dependency identities'
 assert repeat['ownership_identity']=={'id':'urban_phone_booth','owner':'fountain-follow-on-phone-booth'}
 for rel,d in repeat['dependencies'].items():assert sha(ROOT/rel)==d,rel

def verify(h):
 claim=load(ROOT/'ferramentas/urban_phone_booth/ownership.json');assert claim['id']=='urban_phone_booth' and claim['owner']=='fountain-follow-on-phone-booth'
 repeat=load(OUT/'determinism.json');recipe(repeat,h)
 malformed=copy.deepcopy(repeat);malformed['dependencies']={}
 try:recipe(malformed,h)
 except AssertionError:pass
 else:raise AssertionError('Empty recipe negative control accepted')
 a=OUT/'booth_a.glb';assert sha(a)==h==sha(OUT/'booth_b.glb')
 resources=module('booth_publication_resources',ROOT/'ferramentas/forest_lookout_tower/validate.py');res=resources.check(a)
 assert res['status']=='pass' and res['sha256']==h and not res['images']
 doc=resources.Audit(a.read_bytes()).doc
 glass=[m for m in doc['materials'] if m.get('alphaMode')=='BLEND'];assert len(glass)==1
 assert abs(glass[0]['pbrMetallicRoughness']['baseColorFactor'][3]-.32)<1e-6
 normal=load(OUT/'normal-report.json');geo=load(OUT/'geometry-report.json')
 assert normal['pass'] and normal['sha256']==h and geo['passed'] and geo['sha256']==h
 assert set(geo['negative_controls'])=={'raised_post','detached_roof','floating_phone','disconnected_cord','capped_entrance','opaque_pane'} and all(geo['negative_controls'].values())
 assert geo['geometry_script_sha256']==sha(ROOT/'ferramentas/urban_phone_booth/geometry.py')
 face=module('booth_publication_faces',ROOT/'ferramentas/urban_phone_booth/face_checks.py').check(a)
 assert face['passed'] and face['sha256']==h and not face['same_facing_coplanar_overlaps'] and not face['raw_box_volume_pairs']
 receipt=load(OUT/'acceptance-dependencies.json');assert set(receipt)==ACCEPTANCE_DEPS
 for rel,d in receipt.items():assert sha(ROOT/rel)==d,rel
 render=load(OUT/'render-report.json');views={'whole','opposite','top','detail'}
 assert render['source_sha256']==h and render['script_sha256']==sha(ROOT/'ferramentas/urban_phone_booth/render.py')
 assert len(render['images'])==4 and set(render['images'])==views and set(render['view_records'])==views
 for view,digest in render['images'].items():
  p=OUT/(view+'.png');assert sha(p)==digest
  r=render['view_records'][view];assert r['source_sha256']==h and r['sha256']==digest and r['file']==p.name
  with Image.open(p) as im:im.load();assert im.size==(1100,1100)
 visual=load(OUT/'visual-inspection.json');assert visual['source_sha256']==h and visual['images']==render['images'] and visual['technical_preview_inspected'] and not visual['human_appearance_approved']
 inv=module('booth_publication_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==res['meshes']==len(normal['objects'])==38 and inv['triangles']==sum(o['triangles'] for o in normal['objects'])
 assert load(ROOT/'ferramentas/urban_phone_booth/ownership.json')==claim
 return claim,a,inv

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-sha256',required=True);p.add_argument('--check-only',action='store_true');args=p.parse_args();h=args.expected_sha256;assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
 claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True,'empty_recipe_rejected':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 record={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local Mixar/bpy script-authored geometry','materials':'Six analytic finishes, no image or normal maps, no tangent basis verified','glass':'Core glTF BLEND alpha approximately 0.32, not physical refraction'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Uniform finish, simple canopy, rectangular handset and polygonal draped cord.','Static open front and phone prop only; no communication, interaction, animation or gameplay.','Finite contact, seating, aperture and box-overlap checks, not continuous navigation/engineering or general cord self-intersection certification.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/urban_phone_booth/ownership.json')==claim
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
