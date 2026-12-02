"""Finite transformed-triangle support and cavity checks, not certification."""
from pathlib import Path
import argparse,importlib.util,json,hashlib
import numpy as np
R=Path(__file__).resolve().parents[2]
def module(path):
 s=importlib.util.spec_from_file_location('observer_'+path.stem,str(path));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args();digest=hashlib.sha256(a.model.read_bytes()).hexdigest()
 try:
  aud=module(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);r=aud.run();assert not r['errors'] and not r['warnings'];h=module(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=h.transformed_parts(aud);ray=h.ray_hits
  corners=[x+' '+z for x in ['east','west'] for z in ['north','south']];expected={'base','sand'}|{'wall '+n for n in ['north','south','east','west']}|{t+' '+n for t in ['block','seat'] for n in corners};assert set(parts)==expected
  # Define the complete support graph before evaluating it.
  graph=[(name,'base') for name in expected if name.startswith(('block ','wall ')) or name=='sand']+[("seat "+n,"block "+n) for n in corners]
  shell={}
  for name,tri in parts.items():
   edges={};ori={};vol=0
   for t in tri:
    vol+=float(np.dot(t[0],np.cross(t[1],t[2])))/6;v=[tuple(np.round(x,6)) for x in t]
    for i in range(3):
     v1,v2=v[i],v[(i+1)%3];e=tuple(sorted((v1,v2)));edges[e]=edges.get(e,0)+1;ori[e]=ori.get(e,0)+(1 if v1<v2 else -1)
   assert vol>1e-8 and all(n==2 for n in edges.values()) and all(n==0 for n in ori.values()),(name,vol);shell[name]=vol
  bounds={n:(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0)) for n,t in parts.items()}
  # Eight-corner/two-level/axis-aligned proof before exact box overlap.
  for n,t in parts.items():
   pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   assert len(pts)==8 and all(len(np.unique(pts[:,i]))==2 for i in range(3)) and np.all(np.max(np.abs(norm),axis=1)>.99999),n
  def positive_overlap(a,b):
   a=a.reshape(-1,3);b=b.reshape(-1,3)
   return bool(np.all(np.minimum(a.max(axis=0),b.max(axis=0))-np.maximum(a.min(axis=0),b.min(axis=0))>1e-5))
  names=sorted(parts);overlaps=[]
  for i,n in enumerate(names):
   for m in names[i+1:]:
    if positive_overlap(parts[n],parts[m]):overlaps.append((n,m))
  assert not overlaps,overlaps
  assert positive_overlap(parts['base'],parts['base']+np.array([.01,0.,0.]))
  assert abs(bounds['base'][0][1])<1e-6,'base does not meet ground'
  down=np.array([0.,-1.,0.]);contacts=[]
  def contact(u,l):
   lo,hi=bounds[u];x=(lo[0]+hi[0])/2;z=(lo[2]+hi[2])/2;org=np.array([x,2.,z]);up=ray(u_tri,org,down);low=ray(l,org,down)
   return bool(up and low and abs(max(up)-min(low))<1e-5)
  for u,l in graph:
   u_tri=parts[u];assert contact(u,parts[l]),(u,l);assert not contact(u,np.empty((0,3,3))),u
   shifted=u_tri.copy();shifted[:,:,1]+=.03;u_tri=shifted;assert not contact(u,parts[l]),u;contacts.append([u,l])
  rim=min(bounds['wall '+n][1][1] for n in ['east','west','north','south']);assert bounds['sand'][1][1]<rim-1e-5
  # Interior limits come from the actual transformed opposing wall inner faces.
  inner={}
  for axis in [0,2]:
   candidates=[bounds['wall '+n] for n in ['east','west','north','south'] if (bounds['wall '+n][1][axis]-bounds['wall '+n][0][axis])<.5]
   assert len(candidates)==2
   negative=next(b for b in candidates if b[1][axis]<0);positive=next(b for b in candidates if b[0][axis]>0)
   inner[axis]=(float(negative[1][axis]),float(positive[0][axis]))
   assert bounds['sand'][0][axis]>=inner[axis][0]-1e-5 and bounds['sand'][1][axis]<=inner[axis][1]+1e-5
  alltri=np.concatenate(list(parts.values()));sand=parts['sand'];samples=[]
  def clear(tri,x,z):
   org=np.array([x,1.,z]);hits=ray(tri,org,down);sh=ray(sand,org,down)
   return bool(hits and sh and abs(min(hits)-min(sh))<1e-5 and 1-min(sh)<rim-1e-5)
  lid=parts['sand'].copy();lid[:,:,1]+=.2
  for x in [-.9,-.45,0,.45,.9]:
   for z in [-.9,-.45,0,.45,.9]:
    assert clear(alltri,x,z),(x,z);assert not clear(np.concatenate([alltri,lid]),x,z);samples.append([x,z])
  out={'passed':True,'sha256':digest,'base_bottom_y':float(bounds['base'][0][1]),'rim_inner_x_z':inner,'shifted_box_overlap_control_rejected':True,'support_graph':graph,'shell_signed_volumes':shell,'box_proofs':len(parts),'positive_box_overlaps':overlaps,'contacts_and_removed_lifted_controls':contacts,'rim_y':float(rim),'sand_y':float(bounds['sand'][1][1]),'central_all_assembly_ray_samples':samples,'synthetic_lid_rejected':True,'seat_exclusions':'corner seats outside central x,z [-0.9,0.9] grid','limitations':'Finite contact and central ray samples; sand is an explicitly proven closed axis aligned box, no non-box sand geometry is claimed. Not safety, structural, collision, granular simulation or gameplay validation.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n');print('PASS',digest)
if __name__=='__main__':main()
