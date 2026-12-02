"""First publication of the verified local static locker artifact."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/community-empty-swimming-pool';EXE=Path(r'C:\Program Files\Mixar\mixar.exe')
BUILD_DEPS={str(ROOT/'ferramentas/community_empty_swimming_pool/build.py'),str(ROOT/'ferramentas/community_empty_swimming_pool/ownership.json'),str(ROOT/'ferramentas/community_empty_swimming_pool/geometry.py'),str(EXE)}
QA_DEPS={'ferramentas/community_empty_swimming_pool/geometry.py','ferramentas/community_empty_swimming_pool/exported_checks.py','ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def recipe(r,h):
 assert r['passed'] and r['sha256']==h and r['output_sha256']==[h,h]
 assert len(r['snapshots'])==3 and r['snapshots'][0]==r['snapshots'][1]==r['snapshots'][2]
 for receipt in r['snapshots']:
  assert set(receipt)==BUILD_DEPS
  for p,d in receipt.items():assert sha(p)==d,p
 assert len(r['runs'])==2
 for i,run in enumerate(r['runs']):
  assert run['returncode']==0 and sha(OUT/run['log'])==run['log_sha256']
  cmd=run['command'];assert Path(cmd[0])==EXE and '--factory-startup' in cmd
  assert Path(cmd[cmd.index('--python')+1])==ROOT/'ferramentas/community_empty_swimming_pool/build.py'
  assert cmd[cmd.index('--')+1]==('pool_a.glb' if i==0 else 'pool_b.glb')

def verify(h):
 claim=load(ROOT/'ferramentas/community_empty_swimming_pool/ownership.json');assert claim['id']=='community_empty_swimming_pool' and claim['owner']=='fountain-follow-on-community-pool'
 repeat=load(OUT/'determinism.json');recipe(repeat,h)
 bad=copy.deepcopy(repeat);bad['snapshots']=[{},{},{}]
 try:recipe(bad,h)
 except AssertionError:pass
 else:raise AssertionError('Empty build recipe accepted')
 a=OUT/'pool_a.glb';assert sha(a)==h==sha(OUT/'pool_b.glb')
 res=mod('locker_resource',ROOT/'ferramentas/forest_lookout_tower/validate.py').check(a);assert res['status']=='pass' and res['sha256']==h and not res['images']
 normal=load(OUT/'normal-report.json');geo=load(OUT/'exported-geometry.json')
 assert normal['pass'] and normal['sha256']==geo['sha256']==h and geo['passed']
 assert len(geo['negative_controls'])==116 and all(geo['negative_controls'].values())
 assert geo['exported_audit']['passed'] and len(geo['exported_audit']['contacts'])==26 and len(geo['exported_audit']['rays'])==228
 assert len(geo['exported_audit']['boxes'])==12 and not any(geo['exported_audit']['pairs'].values())
 assert all(c['passed'] for c in geo['exported_audit']['contacts'])
 receipt=load(OUT/'acceptance-dependencies.json');assert set(receipt)==QA_DEPS
 for p,d in receipt.items():assert sha(ROOT/p)==d,p
 for p,d in geo['dependencies'].items():assert sha(ROOT/p)==d,p
 render=load(OUT/'render-report.json');assert render['status']=='complete' and render['source_sha256']==h and render['script_sha256']==sha(ROOT/'ferramentas/community_empty_swimming_pool/render.py')
 assert set(render['images'])==set(render['view_records'])=={'whole','opposite','top','detail'} and render['resolution']==[1100,1100] and render['samples']==32
 for view,d in render['images'].items():
  p=OUT/(view+'.png');assert sha(p)==d and render['view_records'][view]['source_sha256']==h and render['view_records'][view]['sha256']==d
  with Image.open(p) as im:im.load();assert im.size==(1100,1100)
 visual=load(OUT/'visual-inspection.json');assert visual['source_sha256']==h and visual['images']==render['images'] and visual['technical_preview_inspected'] and not visual['human_appearance_approved']
 inv=mod('locker_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==res['meshes']==len(normal['objects'])==12 and inv['triangles']==144==sum(o['triangles'] for o in normal['objects'])
 return claim,a,inv

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--expected-sha256',required=True);ap.add_argument('--check-only',action='store_true');args=ap.parse_args();h=args.expected_sha256;assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
 claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True,'empty_recipe_rejected':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 record={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local Mixar/bpy script-authored geometry','materials':'Two analytic PBR finishes, no image maps, no tangent basis checked'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Uniform pale mineral finishes, sharp rectangular edges, no detailed tile maps or wear.','No terrain; external walls visible. Three internal steps are artistic, not safety/accessibility certification.','Empty static shell, no water, plumbing, watertightness, physics, collisions or gameplay.','Planar box and finite ray tests are not engineering or engine acceptance.','Repeatability measured in same environment; bundled exporter not independently hashed.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/community_empty_swimming_pool/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and load(meta)==record
 r={'passed':True,'model':claim['model'],'sha256':h,**inv,'publication':'Exclusive first write, exception rollback, not crash-atomic pair'}
 (OUT/'parent-publication.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2))
if __name__=='__main__':main()