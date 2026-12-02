"""Finite independent transformed-triangle inspection; not certification."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args();digest=hashlib.sha256(a.model.read_bytes()).hexdigest()
 try:
  audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
  dirs=['east','west','north','south']; expected={'base','pedestal','deck','hub'}|{f'{t} {d}' for d in dirs for t in ['seat','seat leg','grip leg inner','grip leg outer','grip bar']};assert set(parts)==expected,(set(parts)^expected)
  graph=[('pedestal','base'),('deck','pedestal'),('hub','deck')]+[(f'{t} {d}','deck') for d in dirs for t in ['seat leg','grip leg inner','grip leg outer']]+[(f'seat {d}',f'seat leg {d}') for d in dirs]+[(f'grip bar {d}',f'grip leg {t} {d}') for d in dirs for t in ['inner','outer']]
  shell={};bounds={}
  for n,t in parts.items():
   edges={};ori={};vol=0
   for tri in t:
    vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;v=[tuple(np.round(x,6)) for x in tri]
    for i in range(3):
     x,y=v[i],v[(i+1)%3];e=tuple(sorted((x,y)));edges[e]=edges.get(e,0)+1;ori[e]=ori.get(e,0)+(1 if x<y else -1)
   assert vol>1e-8 and all(i==2 for i in edges.values()) and all(i==0 for i in ori.values()),n;shell[n]=vol
   bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0))
  assert abs(bounds['base'][0][1])<1e-6
  down=np.array([0.,-1.,0.]);contacts=[]
  def contact(u,l,shift=0,missing=False):
   lo,hi=bounds[l]; ul,uh=bounds[u];xmin=max(lo[0],ul[0]);xmax=min(hi[0],uh[0]);zmin=max(lo[2],ul[2]);zmax=min(hi[2],uh[2]);assert xmax>xmin and zmax>zmin,(u,l)
   ut=parts[u]+np.array([0.,shift,0.]);lt=np.empty((0,3,3)) if missing else parts[l]
   for xf in [.3,.7]:
    for zf in [.3,.7]:
     x=xmin+(xmax-xmin)*xf;z=zmin+(zmax-zmin)*zf;o=np.array([x,2.,z]);uu=ray(ut,o,down);ll=ray(lt,o,down)
     if not uu or not ll or abs(max(uu)-min(ll))>1e-5:return False
   return True
  for u,l in graph:
   assert contact(u,l),(u,l);assert not contact(u,l,.03),(u,l);assert not contact(u,l,missing=True),(u,l);contacts.append([u,l])
  # Boxes alone receive exact overlap claims, only after 8-corner and normal proof.
  names=sorted(expected-{'base','pedestal','deck','hub'})
  for n in names:
   t=parts[n];pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   assert len(pts)==8 and all(len(np.unique(pts[:,i]))==2 for i in range(3)) and np.all(np.max(np.abs(norm),axis=1)>.99999),n
  overlaps=[]
  for i,n in enumerate(names):
   for m in names[i+1:]:
    if np.all(np.minimum(bounds[n][1],bounds[m][1])-np.maximum(bounds[n][0],bounds[m][0])>1e-5):overlaps.append([n,m])
  assert not overlaps,overlaps
  # Bounding boxes are used solely for a separating-axis exclusion: no
  # positive AABB overlap proves no solid overlap, including for cylinders.
  # We never infer an intersection from AABBs of curved parts.
  curved={'base','pedestal','deck','hub'}
  for n in sorted(curved):
   for m in sorted(expected):
    if m==n:continue
    penetration=np.minimum(bounds[n][1],bounds[m][1])-np.maximum(bounds[n][0],bounds[m][0])
    assert np.any(penetration<=1e-5),(n,m,penetration)
  alltri=np.concatenate(list(parts.values())); samples=[]
  def blocked(tri,o,d,length): return any(t<length-1e-6 for t in ray(tri,o,d))
  # Upward finite clearance segments below deck, outside the pedestal.
  for x,z in [(.5,0),(-.5,0),(0,.5),(0,-.5),(.6,.4),(-.6,.4),(.6,-.4),(-.6,-.4)]:
   o=np.array([x,.16,z]);up=np.array([0.,1.,0.]);length=.16
   assert not blocked(alltri,o,up,length),(x,z)
   # Real deck must be hit above the empty segment.
   assert ray(parts['deck'],o,up)
   fake=parts['deck'].copy();fake[:,:,1]-=.12
   assert blocked(np.concatenate([alltri,fake]),o,up,length)
   samples.append([x,z])
  void=[]
  for name in dirs:
   inner=parts['grip leg inner '+name];outer=parts['grip leg outer '+name]
   ci=(bounds['grip leg inner '+name][0]+bounds['grip leg inner '+name][1])/2;co=(bounds['grip leg outer '+name][0]+bounds['grip leg outer '+name][1])/2;mid=(ci+co)/2;radial=co-ci;radial[1]=0;radial/=np.linalg.norm(radial);tangent=np.array([-radial[2],0.,radial[0]])
   mid[1]=.70;o=mid-tangent*.12
   assert not blocked(alltri,o,tangent,.24),name
   assert ray(inner,ci+np.array([0.,.5,0.]),down) and ray(outer,co+np.array([0.,.5,0.]),down)
   fake=inner+(mid-ci);assert blocked(np.concatenate([alltri,fake]),o,tangent,.24),name
   void.append(name)
  out={'passed':True,'sha256':digest,'inventory':sorted(expected),'support_graph':graph,'contacts_distributed_with_lift_controls':contacts,'shell_signed_volumes':shell,'ground_y':float(bounds['base'][0][1]),'exact_box_positive_overlaps':overlaps,'underdeck_samples':samples,'u_void_samples':void,'synthetic_blockers_rejected':True,'limitations':'Finite support and void ray samples; exact overlap checks apply only to proven boxes, no universal cylinder non-overlap or safety certification claimed.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
