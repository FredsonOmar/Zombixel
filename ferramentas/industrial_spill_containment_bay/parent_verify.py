"""Independent acceptance of the exact canonical dry containment model.
All checks concern static geometry/resources, not chemical or structural use.
"""
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-spill-containment-bay'
MODEL=ROOT/'assets/environment_3d/industrial_spill_containment_bay/plataforma_contencao.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 a=load('spill_parent_audit',HERE/'audit.py');old=sys.modules.get('audit');sys.modules['audit']=a
 try:ray=load('spill_parent_rays',HERE/'ray_supplement.py')
 finally:
  if old is None:sys.modules.pop('audit',None)
  else:sys.modules['audit']=old
 reader,objects,attrs,_,corners=a.load(MODEL);errors,joints=a.geometry(objects)
 if attrs or errors or len(objects)!=19:raise ValueError('Canonical resource audit failed')
 results=[]
 for x,y,axis in a.JOINTS:
  def rejected(o):
   e,_=a.geometry(o);return any(('joint bounds '+x+' '+y) in t or ('joint surface '+x+' '+y) in t or ('joint missing '+x+' '+y) in t for t in e)
  changed=copy.deepcopy(objects);del changed[y];checks={'removed_counterpart':rejected(changed)}
  for delta,label in [(.002,'normal_plus'),(-.002,'normal_minus')]:
   changed=copy.deepcopy(objects)
   for tri in changed[y]:
    for p in tri:p[axis]+=delta
   checks[label]=rejected(changed)
  tangent=next(k for k in range(3) if k!=axis);xa=a.EXPECTED[x][tangent];ya=a.EXPECTED[y][tangent]
  # Move the larger footprint's boundary through the smaller footprint's
  # midpoint, rather than translating a long ledge that still covers a slat.
  delta=(xa[0]+xa[1])/2-ya[0] if ya[1]-ya[0]>=xa[1]-xa[0] else xa[1]-(ya[0]+ya[1])/2
  changed=copy.deepcopy(objects)
  for tri in changed[y]:
   for p in tri:p[tangent]+=delta
  checks['partial_patch']=rejected(changed)
  if not all(checks.values()):raise AssertionError(x+' / '+y+str(checks))
  results.append({'joint':x+' / '+y,'controls':checks})
 samples,errors=ray.rays(objects);assert not errors and len(samples)==60
 lid=copy.deepcopy(objects);lid['synthetic_lid']=[[[-.92,.35,-.62],[.92,.35,-.62],[.92,.35,.62]],[[-.92,.35,-.62],[.92,.35,.62],[-.92,.35,.62]]]
 _,closed_errors=ray.rays(lid);nofloor=copy.deepcopy(objects);nofloor.pop('floor');_,nofloor_errors=ray.rays(nofloor)
 assert any(n.startswith('gap_') for n in closed_errors) and any(n.startswith('underside_') for n in nofloor_errors)
 rep=read(OUT/'repeatability.json');required={'ferramentas/industrial_spill_containment_bay/build.py','ferramentas/industrial_spill_containment_bay/ownership.json','ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py'}
 assert rep['passed'] and len(rep['snapshots'])==3 and rep['snapshots'][0]==rep['snapshots'][1]==rep['snapshots'][2] and all(row['exit']==0 for row in rep['logs'])
 for snap in rep['snapshots']:
  assert {Path(p).as_posix() for p in snap}==required
  for p,h in snap.items():assert sha(ROOT/p)==h,p
 assert rep['glb_sha256']==[reader.sha,reader.sha]
 for name in ['build-a','build-b']:assert sha(OUT/'rebuilds'/name/'plataforma_contencao.glb')==reader.sha
 pub=read(OUT/'publication.json');assert pub['passed'] and pub['sha256']==reader.sha and pub['sidecar_sha256']==sha(MODEL.with_suffix('.asset.json')) and pub['publisher_sha256']==sha(HERE/'publish.py')
 folder=OUT/'renders/review-a';m=read(folder/'manifest.json');assert m['sha256']==reader.sha and m['recipe_sha256']==sha(HERE/'render_staging.py')
 for name,h in m['images'].items():
  p=folder/name;assert sha(p)==h
  with Image.open(p) as im:im.load();assert im.size==(1100,850)
 browser=read(HERE/'runtime/browser-validation.json');assert browser['unchanged_model']['sha256']==reader.sha and browser['meshes']==19 and browser['orbit'] and browser['zoom'] and browser['render_errors']==[]
 assert [r['mode'] for r in browser['results']]==['close','crash','unchanged-reopen']
 for row in browser['results']:assert row['launcher_exit']==0 and row['sha256']==reader.sha and row['browser_closed'] and row['supervisor_closed'] and row['listener_closed']
 claim=read(HERE/'ownership.json');drift=[]
 for p in claim['protected']:
  file=ROOT/p['path'];actual=sha(file) if file.exists() else None
  if actual!=p['sha256']:drift.append({'path':p['path'],'baseline':p['sha256'],'current':actual})
 preservation={'baseline_glbs':len(claim['protected']),'unchanged':len(claim['protected'])-len(drift),'changed':drift,'action':'Observed only; no restoration/attribution'}
 run=subprocess.run([sys.executable,str(HERE/'test_publish.py')],capture_output=True,text=True,cwd=ROOT);(OUT/'parent-tests.log').write_text(run.stdout+run.stderr,encoding='utf-8');assert run.returncode==0
 report={'id':'industrial_spill_containment_bay','passed':True,'sha256':reader.sha,'observer_sha256':sha(Path(__file__)),'audit_sha256':sha(HERE/'audit.py'),'ray_supplement_sha256':sha(HERE/'ray_supplement.py'),'helper_sha256':sha(a.HELPER),'meshes':19,'triangles':228,'attribute_corners':corners,'joint_areas':joints,'per_joint_controls':results,'ray_samples':samples,'ray_controls':{'synthetic_lid_rejected':True,'floor_removed_rejected':True},'publisher_tests':4,'publisher_tests_exit':run.returncode,'preservation':preservation,'appearance_approval':'pending user','limits':['Low static artistic platform; no containment, pressure, load, watertightness, material compatibility or engineering certification','Finite rays sample specific aperture locations; no Godot, gameplay, collision or aesthetic human approval']}
 with (OUT/'parent-acceptance.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,allow_nan=False)
 print(json.dumps({'passed':True,'sha256':reader.sha,'joints':len(joints),'joint_negative_controls':sum(len(v['controls']) for v in results),'rays':len(samples),'preservation':preservation}))
if __name__=='__main__':main()
