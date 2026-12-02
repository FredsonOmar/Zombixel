"""Offline checks on transformed export; exact box interfaces and sampled rays."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=hashlib.sha256(a.model.read_bytes()).hexdigest()
 try:
  audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
  corners=[x+' '+y for x in ('west','east') for y in ('south','north')]
  expected={f'{t} {c}' for t in ('pad','plate','post') for c in corners}|{'rail south','rail north'}|{f'top rung {i:02}' for i in range(8)}|{f'access rung {i:02}' for i in range(4)}
  assert set(parts)==expected,(set(parts)^expected)
  bounds={};volumes={}
  for n,t in parts.items():
   edges={};orient={};v=0
   for tri in t:
    v+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;verts=[tuple(np.round(x,6)) for x in tri]
    for i in range(3):
     x,y=verts[i],verts[(i+1)%3];e=tuple(sorted((x,y)));edges[e]=edges.get(e,0)+1;orient[e]=orient.get(e,0)+(1 if x<y else -1)
   assert v>1e-10 and all(k==2 for k in edges.values()) and all(k==0 for k in orient.values()),n
   pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   assert len(pts)==8 and all(len(np.unique(pts[:,i]))==2 for i in range(3)) and np.all(np.max(np.abs(norm),axis=1)>.99999),n
   bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0));volumes[n]=v
  def overlap(a,b):return bool(np.all(np.minimum(a[1],b[1])-np.maximum(a[0],b[0])>1e-5))
  names=sorted(parts);assert not [(n,m) for i,n in enumerate(names) for m in names[i+1:] if overlap(bounds[n],bounds[m])];assert overlap(bounds[names[0]],bounds[names[0]])
  def interface(A,B,axis,dir):
   al,ah=A;bl,bh=B;axes=[i for i in range(3) if i!=axis]
   plane=(ah[axis]-bl[axis]) if dir==1 else (al[axis]-bh[axis])
   overlaps=[min(ah[i],bh[i])-max(al[i],bl[i]) for i in axes]
   # For proven full boxes, cover the smaller projected face on both axes.
   return abs(plane)<1e-5 and all(overlaps[j]>1e-5 and overlaps[j]>=min(ah[i]-al[i],bh[i]-bl[i])-1e-5 for j,i in enumerate(axes))
  graph=[]
  for c in corners:graph += [('plate '+c,'pad '+c,1,-1),('post '+c,'plate '+c,1,-1),('rail '+c.split()[1],'post '+c,1,-1)]
  # glTF Y-up, Z = negative Blender Y.
  for i in range(8):graph += [(f'top rung {i:02}','rail south',2,1),(f'top rung {i:02}','rail north',2,-1)]
  for i in range(4):graph += [(f'access rung {i:02}','post west south',2,1),(f'access rung {i:02}','post west north',2,-1)]
  for u,l,axis,direction in graph:
   A,B=bounds[u],bounds[l];assert interface(A,B,axis,direction),(u,l,A,B)
   moved=[A[0].copy(),A[1].copy()];moved[0][axis]-=direction*.03;moved[1][axis]-=direction*.03
   assert not interface(moved,B,axis,direction),(u,l)
   if u.startswith(('post ','plate ')):
    for ax in (0,2):assert A[0][ax]>=B[0][ax]-1e-5 and A[1][ax]<=B[1][ax]+1e-5,(u,l)
  for c in corners:assert abs(bounds['pad '+c][0][1])<1e-5
  assert all(abs(bounds['pad '+c][0][1]+.03)>1e-5 for c in corners)
  alltri=np.concatenate(list(parts.values()))
  def blocked(t,o,d,L):return any(1e-6<x<L-1e-6 for x in ray(t,np.array(o,float),np.array(d,float)))
  samples=[]
  for h in (.3,1.,1.8):
   o=[-1.2,h,0];d=[1,0,0];L=2.4
   assert not blocked(alltri,o,d,L)
   fake=parts['pad west south'].copy();center=fake.reshape(-1,3).mean(axis=0);fake=(fake-center)*.2+np.array([0,h,0]);assert blocked(np.concatenate([alltri,fake]),o,d,L);samples.append(o)
  for i in range(7):
   x=-.96+i*.32;o=[x,2.0,0];d=[0,1,0];L=.25
   assert not blocked(alltri,o,d,L)
   fake=parts['pad west south'].copy();center=fake.reshape(-1,3).mean(axis=0);fake=(fake-center)*.2+np.array([x,2.1,0]);assert blocked(np.concatenate([alltri,fake]),o,d,L);samples.append(o)
  assert blocked(alltri,[-1.35,-.1,.34],[0,1,0],.3)
  out={'passed':True,'sha256':digest,'inventory':names,'support_graph':graph,'shell_signed_volumes':volumes,'box_overlap_count':0,'duplicate_box_positive_control':True,'clearance_samples':samples,'limitations':'Box interface bounds following 8-corner proof, not triangle clipping. Finite rays; no structural or equipment certification.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
