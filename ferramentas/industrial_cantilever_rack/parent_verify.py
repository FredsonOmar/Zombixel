"""Read-only independent canonical acceptance and per-joint negative controls."""
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-cantilever-rack'
MODEL=ROOT/'assets/environment_3d/industrial_cantilever_rack/estante_bracos.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
 spec=importlib.util.spec_from_file_location('rack_parent_audit',HERE/'audit.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
 reader,objects,attrs,sample,corners=a.load(MODEL);errors,joints=a.geometry(objects)
 if attrs or errors or len(joints)!=12:raise ValueError('Canonical audit failed')
 controls=[]
 for x,y,axis in a.JOINTS:
  key=x+' / '+y
  def rejected(o):
   e,_=a.geometry(o);return any(('joint bounds '+x+' '+y) in t or ('joint surface '+x+' '+y) in t or ('joint missing '+x+' '+y) in t for t in e)
  altered=copy.deepcopy(objects);del altered[y];assert rejected(altered),key+' removed'
  rows={'removed':True}
  for delta,label in [(0.002,'normal_plus'),(-.002,'normal_minus')]:
   altered=copy.deepcopy(objects)
   for tri in altered[y]:
    for p in tri:p[axis]+=delta
   rows[label]=rejected(altered)
  # Move y tangentially so its boundary bisects the independently prescribed patch.
  tangent=next(k for k in range(3) if k!=axis)
  xa=a.EXPECTED[x][tangent];ya=a.EXPECTED[y][tangent]
  # Place the counterpart's midpoint at x's far edge: only half its
  # terminal face remains covered, even when its original height was
  # entirely inside a tall column and a small translation kept full contact.
  delta=xa[1]-(ya[0]+ya[1])/2
  altered=copy.deepcopy(objects)
  for tri in altered[y]:
   for p in tri:p[tangent]+=delta
  rows['partial_patch']=rejected(altered)
  if not all(rows.values()):raise AssertionError(key+str(rows))
  controls.append({'joint':key,'controls':rows})
 repeat=read(OUT/'repeatability.json');expected={'ferramentas/industrial_cantilever_rack/build.py','ferramentas/industrial_cantilever_rack/ownership.json','ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py'}
 assert repeat['passed'] and len(repeat['snapshots'])==3 and repeat['snapshots'][0]==repeat['snapshots'][1]==repeat['snapshots'][2]
 for snap in repeat['snapshots']:
  assert {Path(k).as_posix() for k in snap}==expected
  for path,d in snap.items():assert sha(ROOT/path)==d
 for name in ['build-a','build-b']:assert sha(OUT/'rebuilds'/name/'estante_cantilever.glb')==reader.sha
 assert repeat['glb_sha256']==[reader.sha,reader.sha] and all(v['exit']==0 for v in repeat['logs'])
 pub=read(OUT/'publication.json');assert pub['sha256']==reader.sha and pub['sidecar_sha256']==sha(MODEL.with_suffix('.asset.json')) and pub['publisher_sha256']==sha(HERE/'publish.py')
 render=read(OUT/'renders/review-b/manifest.json');assert render['sha256']==reader.sha and render['recipe_sha256']==sha(HERE/'render_staging.py')
 for name,d in render['images'].items():assert sha(OUT/'renders/review-b'/name)==d
 run=subprocess.run([sys.executable,str(HERE/'test_delivery.py')],text=True,capture_output=True,cwd=ROOT);log=OUT/'parent-tests.log';log.write_text(run.stdout+run.stderr,encoding='utf-8')
 if run.returncode:raise RuntimeError(run.stderr)
 report={'passed':True,'id':'industrial_cantilever_rack','sha256':reader.sha,'canonical':MODEL.relative_to(ROOT).as_posix(),'observer_sha256':sha(Path(__file__)),'auditor_sha256':sha(HERE/'audit.py'),'helper_sha256':sha(ROOT/'ferramentas/workshop_interior/test_assets.py'),'meshes':12,'triangles':144,'attribute_corners':corners,'joint_areas':joints,'per_joint_controls':controls,'viewer_tests_exit':run.returncode,'viewer_tests':4,'test_log_sha256':sha(log),'appearance_approval':'pending user','scope':'Static visual resource, not capacity, engineering, physics, Godot or gameplay'}
 with (OUT/'parent-acceptance.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,allow_nan=False)
 print(json.dumps({'passed':True,'meshes':12,'triangles':144,'joints':len(joints),'per_joint_negative_controls':sum(len(v['controls']) for v in controls),'viewer_tests':4,'sha256':reader.sha}))
if __name__=='__main__':main()
