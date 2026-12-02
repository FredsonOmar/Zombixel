"""Independent Y-up GLB box audit. Read-only input; append-only owned reports."""
import sys
sys.dont_write_bytecode = True
import argparse, copy, hashlib, importlib.util, itertools, json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
HELPER=ROOT/'ferramentas/workshop_interior/test_assets.py'
spec=importlib.util.spec_from_file_location('geometry_readonly',HELPER)
g=importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
EPS=2e-5
# Artist-proposed fixed contract, coordinates in metres, glTF Y-up.
EXPECTED={
 'floor':((-1,1),(0,.08),(-.7,.7)),
 'wall_front':((-1,1),(.08,.32),(.62,.7)),
 'wall_back':((-1,1),(.08,.32),(-.7,-.62)),
 'wall_left':((-1,-.92),(.08,.32),(-.62,.62)),
 'wall_right':((.92,1),(.08,.32),(-.62,.62)),
 'ledge_0':((-.92,.92),(.20,.24),(-.52,-.46)),
 'ledge_1':((-.92,.92),(.20,.24),(.46,.52)),
}
for i in range(12):
 x=-.84+i*.14
 EXPECTED[f'slat_{i:02d}']=((x,x+.08),(.24,.28),(-.52,.52))
JOINTS=[('floor',n,1) for n in ('wall_front','wall_back','wall_left','wall_right')]
JOINTS += [(a,b,0) for a in ('wall_left','wall_right') for b in ('ledge_0','ledge_1')]
JOINTS += [(f'slat_{i:02d}',f'ledge_{j}',1) for i in range(12) for j in range(2)]
JOINTS += [(a,b,2) for a in ('wall_left','wall_right') for b in ('wall_front','wall_back')]
def bounds(t):
 p=np.asarray(t).reshape(-1,3);return p.min(0),p.max(0)
def basis(n,t,face,td,bd):
 proj=td-n*np.dot(n,td); length=np.linalg.norm(proj)
 if length<1e-12:return False,False
 proj/=length
 return bool(abs(np.linalg.norm(n)-1)<.001 and np.dot(n,face)>.999),bool(abs(np.linalg.norm(t[:3])-1)<.001 and abs(np.dot(n,t[:3]))<.001 and abs(abs(t[3])-1)<.001 and np.dot(t[:3],proj)>.999 and np.dot(np.cross(n,t[:3]),bd)*t[3]>0)
def geometry(objects):
 errors=[]; boxes={}; faces={}
 if set(objects)!=set(EXPECTED):errors.append('names: missing '+str(sorted(set(EXPECTED)-set(objects)))+' extra '+str(sorted(set(objects)-set(EXPECTED))))
 for name,ts in objects.items():
  if not ts:errors.append('empty '+name);continue
  lo,hi=bounds(ts);boxes[name]=(lo,hi)
  if name not in EXPECTED:continue
  nominal=np.array(EXPECTED[name]);
  if np.max(np.abs(lo-nominal[:,0]))>EPS or np.max(np.abs(hi-nominal[:,1]))>EPS:errors.append('bounds '+name)
  groups={(a,s):[] for a in range(3) for s in (-1,1)}
  for t in ts:
   t=np.asarray(t);c=np.cross(t[1]-t[0],t[2]-t[0]); mag=np.linalg.norm(c)
   if mag<1e-10:errors.append('degenerate '+name);continue
   n=c/mag;a=int(np.argmax(abs(n)));s=1 if n[a]>0 else -1;plane=hi[a] if s==1 else lo[a]
   if abs(n[a])<.99999 or np.max(abs(t[:,a]-plane))>EPS:errors.append('non-box face '+name);continue
   groups[a,s].append(np.delete(t,a,axis=1).tolist())
  faces[name]=groups
  for (a,s),tris in groups.items():
   axes=[k for k in range(3) if k!=a]; target=np.prod(hi[axes]-lo[axes]); area=sum(abs(g.signed_area(t)) for t in tris)
   tol=EPS*2*sum(hi[axes]-lo[axes])
   if abs(area-target)>tol:errors.append(f'face coverage {name} {a} {s}')
   for t,u in itertools.combinations(tris,2):
    if g.overlap_area(t,u)>EPS*EPS*4:errors.append(f'face overlap {name} {a} {s}')
 joints={}
 for a,b,axis in JOINTS:
  if a not in boxes or b not in boxes:errors.append('joint missing '+a+' '+b);continue
  al,ah=boxes[a];bl,bh=boxes[b]; ab=abs(ah[axis]-bl[axis])<EPS;ba=abs(bh[axis]-al[axis])<EPS
  axes=[k for k in range(3) if k!=axis]; low=np.maximum(al[axes],bl[axes]);high=np.minimum(ah[axes],bh[axes]); size=np.maximum(high-low,0); target=float(np.prod(size))
  na=np.array(EXPECTED[a]);nb=np.array(EXPECTED[b]);nominal=float(np.prod(np.maximum(np.minimum(na[axes,1],nb[axes,1])-np.maximum(na[axes,0],nb[axes,0]),0)))
  if not (ab or ba) or nominal<=0 or abs(target-nominal)>EPS*2*sum(size):errors.append('joint bounds '+a+' '+b);continue
  rect=[[low.tolist(),[high[0],low[1]],high.tolist()],[low.tolist(),high.tolist(),[low[0],high[1]]]]
  areas=[]
  for name,sign in [(a,1 if ab else -1),(b,-1 if ab else 1)]:
   areas.append(sum(g.overlap_area(t,r) for t in faces[name][axis,sign] for r in rect))
  joints[a+' / '+b]={'nominal_area':nominal,'measured_areas':areas}
  if any(abs(v-nominal)>EPS*2*sum(size) for v in areas):errors.append('joint surface '+a+' '+b)
 if 'floor' not in boxes or abs(boxes['floor'][0][1])>EPS:errors.append('datum floor')
 for a,b in itertools.combinations(boxes,2):
  al,ah=boxes[a];bl,bh=boxes[b]; inter=np.minimum(ah,bh)-np.maximum(al,bl)
  if np.all(inter>EPS):errors.append('interpenetration '+a+' '+b)
  for axis in range(3):
   for side in (0,1):
    if abs((al if side==0 else ah)[axis]-(bl if side==0 else bh)[axis])<=EPS and all(inter[k]>EPS for k in range(3) if k!=axis):errors.append('same-facing coplanar '+a+' '+b)
 return errors,joints

def load(model):
 reader=g.GLB(model);objects={};attribute_errors=[];sample=None;corners=0
 for name,idx,m in reader.instances():
  if name in objects:raise ValueError('duplicate node '+name)
  matrix=np.asarray(m);linear=matrix[:3,:3];det=np.linalg.det(linear)
  if det<=1e-10:raise ValueError('singular or mirrored transform unsupported '+name)
  objects[name]=[]
  for prim in reader.doc['meshes'][idx]['primitives']:
   if prim.get('mode',4)!=4 or 'targets' in prim:raise ValueError('unsupported primitive')
   a=prim['attributes'];pos=np.array(reader.accessor(a['POSITION']),dtype=float);n=np.array(reader.accessor(a['NORMAL']),dtype=float);uv=np.array(reader.accessor(a['TEXCOORD_0']),dtype=float);tan=np.array(reader.accessor(a['TANGENT']),dtype=float)
   if any(len(x)!=len(pos) or not np.isfinite(x).all() for x in (pos,n,uv,tan)) or not np.isfinite(pos).all():raise ValueError('invalid attributes '+name)
   ids=reader.accessor(prim['indices']) if 'indices' in prim else list(range(len(pos)))
   if len(ids)%3 or any(not isinstance(i,int) or i<0 or i>=len(pos) for i in ids):raise ValueError('invalid indices')
   for k in range(0,len(ids),3):
    ix=ids[k:k+3];p=pos[ix]@linear.T+matrix[:3,3];objects[name].append(p.tolist());e1=p[1]-p[0];e2=p[2]-p[0];c=np.cross(e1,e2);mag=np.linalg.norm(c);d1=uv[ix[1]]-uv[ix[0]];d2=uv[ix[2]]-uv[ix[0]];d=d1[0]*d2[1]-d1[1]*d2[0]
    if mag<1e-10 or abs(d)<1e-12:attribute_errors.append('degenerate position/uv '+name);continue
    face=c/mag;td=(e1*d2[1]-e2*d1[1])/d;bd=(e2*d1[0]-e1*d2[0])/d
    for v in ix:
     nn=np.linalg.inv(linear).T@n[v];nn/=np.linalg.norm(nn);tt=linear@tan[v,:3];tt/=np.linalg.norm(tt);t=np.r_[tt,tan[v,3]]
     good=basis(nn,t,face,td,bd);corners+=1
     if abs(np.linalg.norm(n[v])-1)>.001 or abs(np.linalg.norm(tan[v,:3])-1)>.001 or not all(good):attribute_errors.append('basis '+name)
     if sample is None:sample=(nn,t,face,td,bd)
 return reader,objects,attribute_errors,sample,corners

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args();out=args.report.resolve();root=(ROOT/'output/industrial-spill-containment-bay/audits').resolve()
 if not out.is_relative_to(root) or out.exists():raise ValueError('unsafe/existing report')
 reader,objects,attr,sample,corners=load(args.model); errors,joints=geometry(objects);errors+=attr;controls={}
 def mutated(label,fn,needle):
  obj=copy.deepcopy(objects)
  try:
   fn(obj);e,_=geometry(obj);controls[label]=any(needle in x for x in e)
  except (KeyError,StopIteration,IndexError):
   controls[label]=False
 def shift(o,name,axis,d):
  for t in o[name]:
   for v in t:v[axis]+=d
 for j in range(2):
  mutated('remove_ledge_'+str(j),lambda o,j=j:o.pop('ledge_'+str(j)),'joint missing')
  mutated('lower_ledge_'+str(j),lambda o,j=j:shift(o,'ledge_'+str(j),1,-.03),'joint bounds')
 for label,d in [('raised',.03),('buried',-.03)]:
  mutated('slat_'+label,lambda o,d=d:shift(o,'slat_00',1,d),'joint bounds')
 mutated('remove_floor',lambda o:o.pop('floor'),'joint missing')
 def remove_floor_top(o):
  ts=o['floor']; idx=next(i for i,t in enumerate(ts) if all(abs(v[1]-.08)<EPS for v in t)); ts.pop(idx)
 mutated('floor_hole',remove_floor_top,'face coverage floor')
 mutated('gap_closed',lambda o:shift(o,'slat_01',0,-.06),'bounds slat_01')
 mutated('inspection_strip_blocked',lambda o:o.update({'obstruction':copy.deepcopy(o['slat_00'])}),'names:')
 mutated('duplicate_box',lambda o:o.update({'duplicate':copy.deepcopy(o['floor'])}),'interpenetration')
 mutated('partial_coplanar',lambda o:(o.update({'duplicate':copy.deepcopy(o['floor'])}),shift(o,'duplicate',2,.2)),'same-facing coplanar')
 mutated('whole_elevated',lambda o:[shift(o,k,1,.03) for k in o],'datum')
 if sample:
  n,t,f,td,bd=sample
  controls['normal_inverted']=not basis(-n,t,f,td,bd)[0]
  for key,tt in [('tangent_length',np.r_[t[:3]*1.5,t[3]]),('tangent_direction',np.r_[-t[:3],t[3]]),('tangent_handedness',np.r_[t[:3],-t[3]])]:controls[key]=not basis(n,tt,f,td,bd)[1]
  controls['uv_degenerate']=abs(np.linalg.det(np.array([[1.,1.],[1.,1.]])))<1e-12
 errors+=['control failed '+k for k,v in controls.items() if not v]
 report={'sha256':reader.sha,'audit_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(HELPER.read_bytes()).hexdigest(),'passed':not errors,'errors':sorted(set(errors)),'controls':controls,'joint_areas':joints,'instances':len(objects),'pairs_checked':len(objects)*(len(objects)-1)//2,'attribute_corners':corners,'position_tolerance':EPS,'limitations':['Boxes must be complete axis-aligned surfaces; mirrored transforms unsupported.','No rendering, Godot import, structural or physics certification.']}
 out.parent.mkdir(parents=True,exist_ok=True)
 encoded=json.dumps(report,indent=2,allow_nan=False,default=lambda x: x.item() if isinstance(x,np.generic) else (_ for _ in ()).throw(TypeError(type(x).__name__)))
 with out.open('x',encoding='utf8') as f:f.write(encoded+'\n')
 print(encoded);return 0 if report['passed'] else 1
if __name__=='__main__':sys.exit(main())
