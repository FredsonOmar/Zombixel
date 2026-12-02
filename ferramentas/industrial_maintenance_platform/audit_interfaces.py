"""Independent interface/shell supplement for revision-01. No engine or physics claims."""
import argparse, hashlib, importlib.util, itertools, json, math, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('audit', HERE/'audit_specific.py'); a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
g=a.g; EPS=a.EPS

def load(path):
 r=g.GLB(path); out={}
 for name,idx,m in r.instances():
  if name in out: raise ValueError('duplicate name '+name)
  if any(abs(m[i][j]-float(i==j))>1e-8 for i in range(4) for j in range(4)): raise ValueError('nonidentity '+name)
  tris=[]
  for p in r.doc['meshes'][idx]['primitives']:
   pos=np.array(r.accessor(p['attributes']['POSITION'])); ids=r.accessor(p['indices'])
   tris.extend([pos[ids[i:i+3]].copy() for i in range(0,len(ids),3)])
  out[name]=tris
 return out

def normal(t):
 n=np.cross(t[1]-t[0],t[2]-t[0]); l=np.linalg.norm(n)
 return n/l if l>1e-12 else np.zeros(3)

def shell(ts):
 # Every welded oriented edge appears exactly twice, reversed; convexity against all face planes.
 edges={}; pts=np.array(ts).reshape(-1,3)
 for t in ts:
  if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<1e-10:return False
  for p,q in zip(t,np.roll(t,-1,axis=0)):
   p=tuple(np.round(p,7));q=tuple(np.round(q,7)); key=tuple(sorted((p,q))); edges.setdefault(key,[]).append((p,q))
  if np.max((pts-t[0])@normal(t))>EPS:return False
 return bool(edges) and all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values())

def face_pairs(ta,tb):
 result=[]
 for i,x in enumerate(ta):
  nx=normal(x)
  for j,y in enumerate(tb):
   if np.dot(nx,normal(y))>-.99999 or max(abs((p-x[0])@nx) for p in y)>EPS:continue
   axis=int(np.argmax(abs(nx))); proj=lambda t:[tuple(p[k] for k in range(3) if k!=axis) for p in t]
   area=g.overlap_area(proj(x),proj(y))
   if area>1e-12:result.append((i,j,area))
 return result

def area(ta,tb): return sum(v for _,_,v in face_pairs(ta,tb))

def contracts():
 c=[]
 for i in range(1,5):
  for j in range(2):c.append((f'Apoio_degrau_{i}_{j}',f'Degrau_{i}',.08*.08,'support'))
 for i,j in itertools.product(range(2),repeat=2):c.append((f'Pe_{i}_{j}','Patamar',.08*.08,'support'))
 for s in range(2):
  for i in range(2):c.append((f'Poste_patamar_{s}_{i}','Patamar',.08*.08,'post base'))
  for i in (0,3):
   c.append((f'Poste_escada_{s}_{i}',f'Degrau_{i+1}',.08*.08,'post base'))
   c.append((f'Poste_escada_{s}_{i}',f'Corrimao_{s}',.08*.08,'sloped rail'))
  c.append((f'Corrimao_{s}',f'Poste_patamar_{s}_0',.08*.08,'rail end'))
  for i in range(2):c.append((f'Guarda_lateral_{s}',f'Poste_patamar_{s}_{i}',.08*.08,'guard end'))
  c.append(('Guarda_fundo',f'Poste_patamar_{s}_1',.08*.08,'back guard'))
 return c

def run(model,report):
 objs=load(model); cs=contracts(); expected={n for x,y,_,_ in cs for n in (x,y)}
 errors=[];controls={}; measurements=[]
 if set(objs)!=expected:errors.append('piece inventory mismatch missing=%s extra=%s'%(sorted(expected-set(objs)),sorted(set(objs)-expected)))
 for n,ts in objs.items():
  if not shell(ts):errors.append('invalid convex closed shell '+n)
 for x,y,nom,kind in cs:
  if x not in objs or y not in objs: errors.append('missing interface '+x+'/'+y);continue
  measured=area(objs[x],objs[y]); tol=EPS*.32
  ok=abs(measured-nom)<=tol
  measurements.append(dict(a=x,b=y,kind=kind,nominal_projected_area_m2=nom,measured_projected_area_m2=measured,tolerance_m2=tol,passed=ok))
  if not ok:errors.append('interface '+x+'/'+y+' area='+str(measured))
  # Each named interface: remove its actual counterpart, independently of global connectivity.
  removed=dict(objs); del removed[y]
  controls['remove:'+x+'/'+y]=(x not in removed or y not in removed or abs(area(removed[x],removed[y])-nom)>tol)
  pairs=sorted(face_pairs(objs[x],objs[y]),key=lambda z:z[2],reverse=True)
  if pairs:
   i,j,contribution=pairs[0]
   for side,idx in ((x,i),(y,j)):
    mutated=[t for k,t in enumerate(objs[side]) if k!=idx]
    loss=nom-(area(mutated,objs[y]) if side==x else area(objs[x],mutated))
    controls['missing_surface:'+side+'@'+x+'/'+y]=loss>tol and not shell(mutated)
  else:controls['missing_surface:'+x+'/'+y]=False
 # SAT and same-facing partial coplanar overlap applied to the actual exported platform.
 ts=objs['Patamar']; moved=[t+np.array([.03,0,0]) for t in ts]
 controls['sat_partial_real']=a.overlap(ts,moved)
 controls['coplanar_partial_real']=any(a.coplanar_significant(x,y) for x in ts for y in moved)
 controls['shell_missing_real_triangle']=not shell(ts[1:])
 # Separation along x beyond the support footprint, not just a tiny tangential motion.
 x,y,nom,_=cs[0]; shifted=[t+np.array([0,.04,0]) for t in objs[x]]
 controls['separated_support']=area(shifted,objs[y])<EPS*.32
 for k,v in controls.items():
  if not v:errors.append('control failed '+k)
 result={'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'observer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'passed':not errors,'errors':errors,'object_count':len(objs),'closed_convex_shells':sum(shell(t) for t in objs.values()),'interfaces':measurements,'controls':controls,'control_count':len(controls),'position_tolerance_m':EPS,'limitations':['Supplement: run original audit_specific separately for SAT pairs, coplanarity, datum, heights, clearance and attributes.','Projected triangle intersections assume convex closed solids, consistent winding and identity transforms; shell and convexity are checked.','Checks geometric interfaces, not structural strength, collision, real loads, gameplay or aesthetic approval.']}
 report.parent.mkdir(parents=True,exist_ok=True)
 if report.exists():raise FileExistsError(report)
 report.write_text(json.dumps(result,indent=2,allow_nan=False,default=lambda o:o.item() if isinstance(o,np.generic) else (_ for _ in ()).throw(TypeError(type(o).__name__)))+'\n',encoding='utf8')
 print(json.dumps({'passed':result['passed'],'errors':errors,'objects':len(objs),'interfaces':len(measurements),'controls':len(controls),'sha256':result['sha256']}));return result['passed']
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args()
 if not args.report.resolve().is_relative_to((a.ROOT/'output/industrial-maintenance-platform').resolve()):raise ValueError('unsafe report')
 raise SystemExit(0 if run(args.model,args.report) else 1)
