"""Independent artistic outline contracts and full-face interface clipping.
Not engineering, ergonomic or functional certification. No model writes.
"""
import argparse,hashlib,importlib.util,json,itertools
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=ROOT/'output/industrial-maintenance-platform'
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
prior=module('platform_interface_nominal',HERE/'audit_interfaces.py')
geo=module('platform_clip_nominal',ROOT/'ferramentas/industrial_cylinder_storage_cage/geometry.py')
EPS=2e-5

def vertices_contract():
 result={}
 def box(n,lo,hi):result[n]=np.array(list(itertools.product(*zip(lo,hi))),dtype=float)
 for i,(start,top) in enumerate([(-1.20,.18),(-.90,.36),(-.60,.54),(-.30,.72)],1):
  box('Degrau_'+str(i),(start,top-.06,-.45),(start+.30,top,.45))
  for j,z in enumerate([-.37,.37]):box(f'Apoio_degrau_{i}_{j}',(start+.03,0,z-.04),(start+.11,top-.06,z+.04))
 box('Patamar',(0,.84,-.70),(1.30,.90,.70))
 for i,x in enumerate([.10,1.12]):
  for j,z in enumerate([-.59,.59]):box(f'Pe_{i}_{j}',(x,0,z-.04),(x+.08,.84,z+.04))
 for side,z in enumerate([-.41,.41]):
  for i,x in enumerate([.10,1.12]):box(f'Poste_patamar_{side}_{i}',(x,.90,z-.04),(x+.08,1.91,z+.04))
  box(f'Guarda_lateral_{side}',(.18,1.83,z-.04),(1.12,1.91,z+.04))
  # Explicit corner positions, independent from the producer's plane function.
  for i,l,r,base,yl,yr in [(0,-1.15,-1.07,.18,1.08,1.128),(3,-.25,-.17,.72,1.62,1.668)]:
   result[f'Poste_escada_{side}_{i}']=np.array([(x,y,zz) for x,low,high in [(l,base,yl),(r,base,yr)] for y in (low,high) for zz in (z-.04,z+.04)])
  result[f'Corrimao_{side}']=np.array([(x,y,zz) for x,low,high in [(-1.15,1.08,1.16),(.10,1.83,1.91)] for y in (low,high) for zz in (z-.04,z+.04)])
 box('Guarda_fundo',(1.12,1.83,-.37),(1.20,1.91,.37))
 return result

def outline(ts,expected):
 if not ts:return False
 actual=np.unique(np.asarray(ts).reshape(-1,3),axis=0)
 if len(actual)!=len(expected):return False
 distance=np.linalg.norm(actual[:,None,:]-expected[None,:,:],axis=2)
 return bool(np.all(distance.min(axis=0)<=EPS) and np.all(distance.min(axis=1)<=EPS) and prior.shell(ts))

def interfaces():
 rows=[]
 for i in range(1,5):
  for j in range(2):rows.append((f'Apoio_degrau_{i}_{j}',f'Degrau_{i}',[0,1,0]))
 for i,j in itertools.product(range(2),repeat=2):rows.append((f'Pe_{i}_{j}','Patamar',[0,1,0]))
 for s in range(2):
  for i in range(2):rows.append((f'Poste_patamar_{s}_{i}','Patamar',[0,-1,0]))
  for i in (0,3):
   rows.append((f'Poste_escada_{s}_{i}',f'Degrau_{i+1}',[0,-1,0]))
   rows.append((f'Poste_escada_{s}_{i}',f'Corrimao_{s}',[-.6,1,0]))
  rows.append((f'Corrimao_{s}',f'Poste_patamar_{s}_0',[1,0,0]))
  for i in range(2):rows.append((f'Guarda_lateral_{s}',f'Poste_patamar_{s}_{i}',[-1 if i==0 else 1,0,0]))
  rows.append(('Guarda_fundo',f'Poste_patamar_{s}_1',[0,0,-1 if s==0 else 1]))
 return rows

def audit(path):
 objs=prior.load(path);nominal=vertices_contract();errors=[];shapes=[];controls={};measurements=[]
 if set(objs)!=set(nominal):errors.append('Inventory differs from independent outline contracts')
 for name,expected in nominal.items():
  ts=objs.get(name,[]);ok=outline(ts,expected);shapes.append({'name':name,'nominal_vertices':expected.tolist(),'passed':ok})
  if not ok:errors.append('Nominal outline '+name)
  shifted=[t+np.array([.002,0,0]) for t in ts];controls['outline shifted '+name]=not outline(shifted,expected)
  if ts:
   changed=[t.copy() for t in ts]
   # Same-area translation already rejected; a missing surface must fail too.
   controls['outline missing triangle '+name]=not outline(changed[1:],expected)
 for child,support,normal in interfaces():
  ct,st=objs.get(child,[]),objs.get(support,[]);m=geo.coverage(ct,st,normal);key=child+' / '+support;measurements.append({'child':child,'support':support,**m})
  if not m['passed']:errors.append('Incomplete opposing full face '+key)
  controls['removed '+key]=not geo.coverage(ct,[],normal)['passed']
  n=geo.unit(np.asarray(normal,dtype=float))
  for sign,label in [(1,'penetration'),(-1,'separation')]:controls[label+' '+key]=not geo.coverage([t+n*sign*.002 for t in ct],st,normal)['passed']
  faces=geo.face(ct,normal);opposite=geo.face(st,-n)
  if faces and opposite:
   edge=faces[0][1]-faces[0][0];v=geo.unit(edge-n*np.dot(edge,n))
   if v is None:raise ValueError('Invalid tangential basis')
   cp=np.asarray(faces).reshape(-1,3)@v;sp=np.asarray(opposite).reshape(-1,3)@v
   delta=(cp.min()+cp.max())/2-sp.min();partial=geo.coverage(ct,[t+v*delta for t in st],normal)
   controls['partial coverage '+key]=bool(not partial['passed'] and partial.get('covered_area',0)>partial.get('area_budget',0))
  else:controls['partial coverage '+key]=False
 for k,v in controls.items():
  if not v:errors.append('Mutation not rejected '+k)
 return {'id':'industrial_maintenance_platform','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'observer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'passed':not errors,'errors':errors,'nominal_shapes':shapes,'interfaces':measurements,'negative_controls':controls,'tolerance_m':EPS,'limits':['Independent artistic positions/outline contract plus full actual face clipping, not structural or engineering certification','Closed convex pieces verified; no internal self-intersection simulation or physical loads','Do not infer ergonomics, safety or gameplay from equal stair rises']}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args();target=args.report.resolve()
 if not target.is_relative_to(OUT.resolve()) or target.exists():raise ValueError('Unowned/existing report')
 result=audit(args.model.resolve());target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps({'passed':result['passed'],'errors':result['errors'],'shapes':len(result['nominal_shapes']),'interfaces':len(result['interfaces']),'controls':len(result['negative_controls'])}));raise SystemExit(0 if result['passed'] else 1)
