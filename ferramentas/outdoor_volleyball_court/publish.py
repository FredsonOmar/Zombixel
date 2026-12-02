"""First-publish only the verified, hash-bound court; never rebuild or render."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/outdoor-volleyball-court'
BUILD_DEPS={str(ROOT/'ferramentas/outdoor_volleyball_court/build.py'),str(ROOT/'ferramentas/outdoor_volleyball_court/ownership.json'),r'C:\Program Files\Mixar\mixar.exe'}
ACCEPTANCE_DEPS={'ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/outdoor_volleyball_court/candidate_qa.py','ferramentas/outdoor_volleyball_court/candidate_mutations.py','ferramentas/outdoor_volleyball_court/parent_checks.py','ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def recipe(r,h):
 assert r['status']=='pass' and r['returncodes']==[0,0] and r['output_sha256']==[h,h]
 snapshots=r['dependency_hashes_before_between_after'];assert len(snapshots)==3
 for receipt in snapshots:
  assert set(receipt)==BUILD_DEPS,'Missing or unknown build inputs'
  for p,d in receipt.items():assert sha(p)==d,p
 assert snapshots[0]==snapshots[1]==snapshots[2]
 assert len(r['commands'])==2
 for index,cmd in enumerate(r['commands']):
  assert Path(cmd[0])==Path(r'C:\Program Files\Mixar\mixar.exe') and '--factory-startup' in cmd
  assert Path(cmd[cmd.index('--python')+1])==ROOT/'ferramentas/outdoor_volleyball_court/build.py'
  assert Path(cmd[cmd.index('--')+1])==OUT/('court_a.glb' if index==0 else 'court_b.glb')

def verify(h):
 claim=load(ROOT/'ferramentas/outdoor_volleyball_court/ownership.json');assert claim['id']=='outdoor_volleyball_court' and claim['owner']=='fountain-follow-on-volleyball-court'
 repeat=load(OUT/'determinism.json');recipe(repeat,h)
 invalid=copy.deepcopy(repeat);invalid['dependency_hashes_before_between_after']=[{},{},{}]
 try:recipe(invalid,h)
 except AssertionError:pass
 else:raise AssertionError('Empty build recipe accepted')
 a=OUT/'court_a.glb';assert sha(a)==h==sha(OUT/'court_b.glb')
 res=module('court_publication_resources',ROOT/'ferramentas/forest_lookout_tower/validate.py').check(a)
 assert res['status']=='pass' and res['sha256']==h and not res['images']
 normal=load(OUT/'normal-report.json');geo=load(OUT/'parent-geometry.json');mutation=load(OUT/'candidate-mutation-report.json')
 assert normal['pass'] and normal['sha256']==geo['sha256']==mutation['sha256']==h
 assert geo['passed'] and geo['base_audit']['passed'] and mutation['passed']
 assert geo['support_count']==939 and len(geo['base_audit']['measurements']['openings'])==450
 assert len(geo['negative_controls'])==17 and all(geo['negative_controls'].values())
 assert len(mutation['checks'])==37 and all(c['detected'] for c in mutation['checks'])
 assert not geo['base_audit']['measurements']['positive_overlaps']
 receipt=load(OUT/'acceptance-dependencies.json');assert set(receipt)==ACCEPTANCE_DEPS
 for rel,d in receipt.items():assert sha(ROOT/rel)==d,rel
 for rel,d in geo['dependencies'].items():assert sha(ROOT/rel)==d,rel
 render=load(OUT/'render-manifest.json');views={'whole','opposite','top','detail'}
 assert render['status']=='complete' and render['model_sha256']==h and Path(render['model'])==a
 assert render['script_sha256']==sha(ROOT/'ferramentas/outdoor_volleyball_court/render.py')
 assert render['resolution']==[1100,850] and render['samples']==32 and len(render['images'])==4
 assert {im['view'] for im in render['images']}==views
 normalized=load(OUT/'render-report.json');assert normalized['source_sha256']==h and normalized['script_sha256']==render['script_sha256']
 expected={im['view']:im['sha256'] for im in render['images']};assert normalized['images']==expected
 for im in render['images']:
  p=ROOT/im['file'];assert p==OUT/(im['view']+'.png') and sha(p)==im['sha256']
  with Image.open(p) as picture:picture.load();assert picture.size==(1100,850)
 visual=load(OUT/'visual-inspection.json');assert visual['source_sha256']==h and visual['images']==expected and visual['technical_preview_inspected'] and not visual['human_appearance_approved']
 inv=module('court_publication_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==res['meshes']==len(normal['objects'])==487 and inv['triangles']==5844==sum(o['triangles'] for o in normal['objects'])
 assert load(ROOT/'ferramentas/outdoor_volleyball_court/ownership.json')==claim
 return claim,a,inv

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-sha256',required=True);p.add_argument('--check-only',action='store_true');args=p.parse_args();h=args.expected_sha256
 assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
 claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True,'empty_recipe_rejected':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 record={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local script-authored Mixar/bpy geometry, not GUI modeling or external generation','materials':'Five analytic PBR finishes, no texture or normal maps; tangent basis not checked'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Plain uniform slab, straight square-section posts and rigid rectangular net, not photorealistic cloth.','487 separate component meshes are not engine-optimized draw calls; merging/LODs remain pending.','No ball, sport simulation, net physics, collisions, animation, Godot import or gameplay.','Finite grid rays and planar-box support are not structural, safety or sport certification.','Two identical local builds; bundled exporter not independently hashed and cross-version determinism not tested.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/outdoor_volleyball_court/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and load(meta)==record
 r={'passed':True,'model':claim['model'],'sha256':h,**inv,'publication':'Exclusive first-write files; exception rollback, not crash-atomic two-file commit'}
 (OUT/'parent-publication.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
