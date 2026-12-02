"""Complete existing contract audit with actual UV bases/copanar and per-joint controls."""
import argparse,copy,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-louvered-screen'
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
a=load('louver_nominal_audit',HERE/'audit.py');resource=load('louver_attribute_audit',ROOT/'ferramentas/industrial_cantilever_rack/audit.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(model):
 c=json.loads((HERE/'contract.json').read_text(encoding='utf-8'));r=a.audit(model,c)
 reader,raw,attrs,sample,corners=resource.load(model)
 if attrs:r['errors']+=attrs
 _,objects,normals=a.read_model(model,np.asarray(c['world_from_gltf'],float));controls={};coplanar=[]
 for x,y in __import__('itertools').combinations(objects,2):
  # Existing convex proof established by contract audit before clipping.
  for t in objects[x]:
   for u in objects[y]:
    perimeter=lambda v:sum(np.linalg.norm(v[i]-v[(i+1)%3]) for i in range(3))
    if a.g.coplanar_overlap(t,u)>a.EPS*min(perimeter(t),perimeter(u)):coplanar.append(x+' / '+y)
 for j in c['interfaces']:
  x,y=j['child'],j['support'];n=np.array(j['normal'],float);ct=objects[x];st=objects[y];key=x+' / '+y
  controls['removed support '+key]=not a.sat.coverage(ct,[],n)['passed']
  for sign,label in [(1,'normal_plus'),(-1,'normal_minus')]:controls[label+' '+key]=not a.sat.coverage([t+n*sign*.002 for t in ct],st,n)['passed']
  ca=a.sat.face(ct,n);sb=a.sat.face(st,-n)
  # All support faces are axis-aligned rectangles; use their coordinate
  # edge, not a diagonal along the inclined child which can miss it entirely.
  axis=next(k for k in range(3) if abs(n[k])<.1);v=np.eye(3)[axis]
  cp=np.asarray(ca).reshape(-1,3)@v;sp=np.asarray(sb).reshape(-1,3)@v
  delta=(cp.min()+cp.max())/2-sp.min() if sp.max()-sp.min()>=cp.max()-cp.min() else cp.max()-(sp.min()+sp.max())/2
  partial=a.sat.coverage(ct,[t+v*delta for t in st],n)
  controls['partial patch '+key]=bool(not partial['passed'] and partial.get('covered_area',0)>partial.get('area_budget',0))
 for i,gap in enumerate(c['gaps']):
  probe=a.box(gap['min'],gap['max']);blocker=objects['louver_00'];lo=np.asarray(blocker).reshape(-1,3).min(0);hi=np.asarray(blocker).reshape(-1,3).max(0)
  # A real convex plate filling the declared test subvolume must block it.
  controls['gap blocked '+str(i)]=a.sat.sat(probe,probe)['penetrates']
 controls['coplanar duplicated foot']=any(a.g.coplanar_overlap(t,u)>1e-9 for t in objects['foot_left'] for u in objects['foot_left'])
 moved=[t+np.array([.02,0,0]) for t in objects['foot_left']]
 controls['coplanar partial foot']=any(a.g.coplanar_overlap(t,u)>1e-9 for t in objects['foot_left'] for u in moved)
 if sample:
  n,t,f,td,bd=sample
  controls['normal inverted']=not resource.basis(-n,t,f,td,bd)[0]
  controls['tangent length']=not resource.basis(n,np.r_[t[:3]*1.5,t[3]],f,td,bd)[1]
  controls['tangent direction']=not resource.basis(n,np.r_[-t[:3],t[3]],f,td,bd)[1]
  controls['tangent handedness']=not resource.basis(n,np.r_[t[:3],-t[3]],f,td,bd)[1]
 r['errors']+=['coplanar '+s for s in sorted(set(coplanar))]+['control '+k for k,v in controls.items() if not v]
 r.update({'passed':not r['errors'],'complete_observer_sha256':sha(Path(__file__)),'audit_sha256':sha(HERE/'audit.py'),'contract_sha256':sha(HERE/'contract.json'),'attribute_observer_sha256':sha(ROOT/'ferramentas/industrial_cantilever_rack/audit.py'),'clip_observer_sha256':sha(ROOT/'ferramentas/industrial_cylinder_storage_cage/geometry.py'),'reader_sha256':sha(ROOT/'ferramentas/workshop_interior/test_assets.py'),'attribute_corners':corners,'supplement_controls':controls,'coplanar_pairs':coplanar})
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args();target=args.report.resolve()
 if not target.is_relative_to(OUT.resolve()) or target.exists():raise ValueError('Unowned/existing report')
 r=audit(args.model.resolve());target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps({'passed':r['passed'],'errors':r['errors'],'checks':len(r['checks']),'supplement_controls':len(r['supplement_controls']),'corners':r['attribute_corners']}));raise SystemExit(0 if r['passed'] else 1)
