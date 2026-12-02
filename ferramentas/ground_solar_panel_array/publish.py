"""First-publish only the current hash-bound solar candidate; never author or render."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/ground-solar-panel-array'
EXE=Path(r'C:\Program Files\Mixar\mixar.exe')
EXPORTER=Path(r'C:\Program Files\Mixar\5.2\scripts\addons_core\io_scene_gltf2')
ACCEPTANCE_DEPS={'ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def recipe(receipt,h):
 assert receipt['expected_model_sha256']==h and receipt['status'].startswith('PASS:')
 exporters={str(p) for p in EXPORTER.rglob('*') if p.is_file() and p.suffix not in ('.pyc','.pyo') and '__pycache__' not in p.parts}
 required=exporters|{str(ROOT/'ferramentas/ground_solar_panel_array'/n) for n in ('build.py','ownership.json','production.json')}|{str(EXE)}
 assert len(exporters)==receipt['exporter_file_count'] and len(required)>4
 snapshots=receipt['snapshots'];assert [s['phase'] for s in snapshots]==['before','between','after']
 for snapshot in snapshots:
  assert set(snapshot['files'])==required,'Missing or unexpected recipe inputs'
  for p,d in snapshot['files'].items():assert sha(p)==d,p
  assert snapshot['models']=={str(OUT/'solar_a.glb'):h,str(OUT/'solar_b.glb'):h}
 assert snapshots[0]['files']==snapshots[1]['files']==snapshots[2]['files']
 assert len(receipt['runs'])==2
 for i,run in enumerate(receipt['runs']):
  assert run['returncode']==0 and sha(run['log'])==run['log_sha256']
  cmd=run['command'];assert Path(cmd[0])==EXE and '--factory-startup' in cmd
  assert Path(cmd[cmd.index('--python')+1])==ROOT/'ferramentas/ground_solar_panel_array/build.py'
  assert Path(cmd[cmd.index('--')+1])==OUT/('solar_a.glb' if i==0 else 'solar_b.glb')

def verify(h):
 claim=load(ROOT/'ferramentas/ground_solar_panel_array/ownership.json');assert claim['id']=='ground_solar_panel_array' and claim['owner']=='fountain-follow-on-solar-array'
 receipt=load(OUT/'repro-receipt.json');recipe(receipt,h)
 invalid=copy.deepcopy(receipt)
 for s in invalid['snapshots']:s['files']={}
 try:recipe(invalid,h)
 except AssertionError:pass
 else:raise AssertionError('Empty recipe accepted')
 a=OUT/'solar_a.glb';assert sha(a)==h==sha(OUT/'solar_b.glb')
 audit=module('solar_publication_resources',ROOT/'ferramentas/forest_lookout_tower/validate.py');res=audit.check(a)
 assert res['status']=='pass' and res['sha256']==h and not res['images']
 normal=load(OUT/'independent-20261105-audit-6327-normal.json');geo=load(OUT/'parent-geometry.json')
 assert normal['pass'] and normal['sha256']==geo['sha256']==h and geo['passed']
 assert geo['mesh_count']==geo['convex_count']==133 and len(geo['coverage'])==154 and len(geo['clearance_samples'])==15
 assert not geo['errors'] and not geo['invalid'] and not geo['overlaps'] and not geo['exterior_coplanar']
 expected={f'panel_{i}' for i in range(4)}|{f'frame_{i}_{s}' for i in range(4) for s in ('left','right','top','bottom')}|{f'cell_{i}_{r}_{c}' for i in range(4) for r in range(6) for c in range(4)}|{f'{part}_{i}_{s}' for part in ('base','leg') for i in range(3) for s in ('front','back')}|{'rail_front','rail_back'}|{f'brace_{i}' for i in range(3)}
 assert {o['name'] for o in normal['objects']}==expected
 assert all(c['passed'] for c in geo['coverage']) and len(geo['negative_controls'])==159
 for control in geo['negative_controls']:
  flags=[v for v in control.values() if isinstance(v,bool)];assert flags and all(flags)
 assert all(c['passed'] and c['synthetic_blocker_detected'] for c in geo['clearance_samples'])
 acceptance=load(OUT/'acceptance-dependencies.json');assert set(acceptance)==ACCEPTANCE_DEPS
 for rel,d in acceptance.items():assert sha(ROOT/rel)==d,rel
 render=load(OUT/'render-final/render-manifest.json');assert render['model_sha256']==h and render['script_sha256']==sha(ROOT/'ferramentas/ground_solar_panel_array/render.py')
 assert Path(render['reimported_glb'])==a and render['samples']==32 and render['resolution']==[1100,1100] and render['imported_mesh_objects']==133
 views={Path(v['file']).stem:v for v in render['views']};assert set(views)=={'whole','rear_underside','top','detail'} and len(render['views'])==4
 for view in views.values():
  p=Path(view['file']);assert p.parent==OUT/'render-final' and sha(p)==view['sha256']
  with Image.open(p) as image:image.load();assert image.size==(1100,1100)
 visual=load(OUT/'visual-inspection.json');assert visual['source_sha256']==h and visual['images']=={n:v['sha256'] for n,v in views.items()} and visual['technical_preview_inspected'] and not visual['human_appearance_approved']
 inv=module('solar_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py').glb_inventory(a)
 assert inv['meshes']==res['meshes']==len(normal['objects'])==133 and inv['triangles']==1596==sum(o['triangles'] for o in normal['objects'])
 assert load(ROOT/'ferramentas/ground_solar_panel_array/ownership.json')==claim
 return claim,a,inv

def main():
 p=argparse.ArgumentParser();p.add_argument('--expected-sha256',required=True);p.add_argument('--check-only',action='store_true');args=p.parse_args();h=args.expected_sha256;assert len(h)==64 and all(c in '0123456789abcdef' for c in h)
 claim,a,inv=verify(h)
 if args.check_only:print(json.dumps({'passed':True,'sha256':h,'check_only':True,'empty_recipe_rejected':True}));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 record={'id':claim['id'],'label':claim['label'],'sha256':h,'meshes':inv['meshes'],'triangles':inv['triangles'],'bounds_gltf':inv['bounds'],'dimensions_gltf':inv['dimensions'],'provenance':{'method':'Original local Mixar/bpy script-authored geometry, not GUI or external generation','materials':'Four analytic PBR finishes; no image or normal maps, zero tangent corners checked'},'scope':claim['scope'],'human_appearance_approved':False,'engine_integration':False,'limitations':['Uniform square-section metallic supports and simplified blue cell segmentation, not photorealistic.','No inverter, wiring, energy simulation, physics, collision, LOD, animation or gameplay.','Finite clearance samples; coverage of panel/rail strip is not complete panel-bottom support or engineering certification.','Historical 10mm proximity audit remains RED; superseded by fixed-target face-clipping audit, not relabeled as passing.','Same-environment repeated builds; not all operating system/runtime libraries inventoried.']}
 model.parent.mkdir(parents=True,exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(a.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and load(ROOT/'ferramentas/ground_solar_panel_array/ownership.json')==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and load(meta)==record
 r={'passed':True,'model':claim['model'],'sha256':h,**inv,'publication':'Exclusive first-write files, exception rollback; not crash-atomic two-file commit'}
 (OUT/'parent-publication.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
