"""Finite-sample exported-triangle inventory, joints, shells and openings."""
from pathlib import Path
import argparse, hashlib, importlib.util, itertools, json
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def verify(model):
 audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(model);report=audit.run();assert not report['errors'] and not report['warnings']
 helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
 expected={'pad','footplate','pedestal','firebox floor','wall left','wall right','wall back','front lip','ledge left','ledge right','handle leg front','handle leg back','handle crossbar'}|{f'grate bar {i:02d}' for i in range(9)}
 assert set(parts)==expected,(set(parts)^expected)
 bounds={};volumes={}
 for n,t in parts.items():
  edges={};orientation={};volume=0
  for tri in t:
   volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;v=[tuple(np.round(p,6)) for p in tri]
   for i in range(3):
    a,b=v[i],v[(i+1)%3];e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1;orientation[e]=orientation.get(e,0)+(1 if a<b else -1)
  assert volume>1e-10 and all(v==2 for v in edges.values()) and all(v==0 for v in orientation.values()),n
  pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);levels=[np.unique(pts[:,i]) for i in range(3)];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None]
  assert len(pts)==8 and all(len(v)==2 for v in levels) and set(map(tuple,pts))==set(itertools.product(*levels)) and np.all(np.max(np.abs(normal),axis=1)>.99999),n
  bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0));volumes[n]=volume
 def overlaps(b):
  return [(a,c) for a,c in itertools.combinations(b,2) if np.all(np.minimum(b[a][1],b[c][1])-np.maximum(b[a][0],b[c][0])>1e-5)]
 assert not overlaps(bounds),overlaps(bounds)
 dup=dict(bounds);dup['duplicate pad']=bounds['pad'];assert overlaps(dup)
 graph=[('pad','footplate',1),('footplate','pedestal',1),('pedestal','firebox floor',1)]+[('firebox floor',n,1) for n in ['wall left','wall right','wall back','front lip']]+[('wall left','ledge left',0),('ledge right','wall right',0)]
 graph += [('ledge '+side,f'grate bar {i:02d}',1) for side in ['left','right'] for i in range(9)]
 graph += [('wall right','handle leg '+side,0) for side in ['front','back']]+[('handle leg '+side,'handle crossbar',0) for side in ['front','back']]
 def contact(a,b,axis,remove=False,shift=0):
  A=parts[a].copy();B=parts[b].copy();B[:,:,axis]+=shift
  alo,ahi=A.reshape(-1,3).min(0),A.reshape(-1,3).max(0);blo,bhi=B.reshape(-1,3).min(0),B.reshape(-1,3).max(0)
  orth=[i for i in range(3) if i!=axis];lo=np.maximum(alo,blo);hi=np.minimum(ahi,bhi)
  if any(hi[i]-lo[i]<1e-6 for i in orth):return False
  if remove:A=np.empty((0,3,3))
  for f,g in itertools.product([.25,.75],repeat=2):
   o=np.zeros(3);o[axis]=min(alo[axis],blo[axis])-.1;o[orth[0]]=lo[orth[0]]+f*(hi[orth[0]]-lo[orth[0]]);o[orth[1]]=lo[orth[1]]+g*(hi[orth[1]]-lo[orth[1]]);d=np.eye(3)[axis];aa=ray(A,o,d);bb=ray(B,o,d)
   if not aa or not bb or min(abs(max(aa)-min(bb)),abs(max(bb)-min(aa)))>1e-5:return False
  return True
 for a,b,axis in graph:
  assert contact(a,b,axis),(a,b,axis)
  assert not contact(a,b,axis,remove=True)
  # Translate away along the outward direction determined from the actual bounds.
  sign=1 if bounds[b][0][axis]>=bounds[a][1][axis]-1e-5 else -1
  assert not contact(a,b,axis,shift=sign*.03),(a,b,'shift')
 assert abs(bounds['pad'][0][1])<1e-6
 alltri=np.concatenate(list(parts.values()));down=np.array([0.,-1.,0.]);void=[];solid=[]
 for i in range(8):
  # Blender y becomes negative glTF z.
  z=-(-.18+(i+.5)*.045)
  for x in [-.2,0,.2]:
   o=np.array([x,1.1,z]);hits=ray(alltri,o,down);assert hits and abs(min(hits)-(1.1-.75))<1e-5,(o,hits)
   blocker=parts['firebox floor'].copy();blocker[:,:,1]+=.20
   assert min(ray(np.concatenate([alltri,blocker]),o,down))<1.1-.75-.01
   void.append(o.tolist())
 for i in range(9):
  o=np.array([0,1.1,-(-.18+i*.045)]);hits=ray(alltri,o,down);assert hits and abs(min(hits)-(1.1-.854))<1e-5;solid.append(o.tolist())
 hv=[]
 for x,z in itertools.product([.35,.40,.43],[-.08,0,.08]):
  o=np.array([x,1.05,z]);hits=ray(alltri,o,down);assert not any(h<.25 for h in hits),(o,hits)
  blocker=parts['handle crossbar'].copy();blocker[:,:,0]-=.06
  # A translated copy on the same sample point provides a true blocker.
  center=blocker.reshape(-1,3).mean(0);blocker+=np.array([x-center[0],0,z-center[2]])
  assert any(h<.25 for h in ray(np.concatenate([alltri,blocker]),o,down));hv.append(o.tolist())
 return {'passed':True,'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'inventory':sorted(parts),'support_graph':graph,'contact_samples_per_joint':4,'shell_signed_volumes':volumes,'exact_box_positive_overlaps':[],'duplicate_box_rejected':True,'missing_specific_support_and_displaced_controls':True,'grate_void_rays':void,'solid_bar_rays':solid,'synthetic_cap_rejected':True,'handle_void_rays':hv,'handle_blocker_rejected':True,'tolerance_m':1e-5,'limitations':'Finite samples, not structural physics, collision, gameplay, or aesthetic approval.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 try:r=verify(a.model)
 except Exception as e:
  r={'passed':False,'sha256':hashlib.sha256(a.model.read_bytes()).hexdigest(),'error':repr(e)};a.report.write_text(json.dumps(r,indent=2)+'\n');raise
 a.report.write_text(json.dumps(r,indent=2)+'\n');print('PASS',r['sha256'])
if __name__=='__main__':main()
