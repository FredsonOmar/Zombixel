"""Finite exported triangle checks. Not physics, collision or aesthetics."""
from pathlib import Path
import argparse, hashlib, importlib.util, itertools, json
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def verify(model):
 audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(model);report=audit.run();assert not report['errors'] and not report['warnings']
 normal_samples=0
 for mesh in audit.doc['meshes']:
  for p in mesh['primitives']:
   pos=np.asarray(audit.accessor(p['attributes']['POSITION'])[1],float);norm=np.asarray(audit.accessor(p['attributes']['NORMAL'])[1],float)
   ids=np.asarray(audit.accessor(p['indices'])[1],int).reshape(-1,3)
   for a,b,c in ids:
    face=np.cross(pos[b]-pos[a],pos[c]-pos[a]);face/=np.linalg.norm(face)
    assert all(np.dot(face,norm[i])>.99 for i in (a,b,c))
    normal_samples+=3
 helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
 names={'pad','pedestal','bowl with integral recessed drain','spout foot','spout cap'};assert set(parts)==names
 bounds={};volumes={}
 for n,t in parts.items():
  edges={};orientation={};volume=0
  for tri in t:
   volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;v=[tuple(np.round(p,6)) for p in tri]
   for i in range(3):
    a,b=v[i],v[(i+1)%3];e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1;orientation[e]=orientation.get(e,0)+(1 if a<b else -1)
  assert volume>1e-10 and all(v==2 for v in edges.values()) and all(v==0 for v in orientation.values()),(n,volume)
  pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);levels=[np.unique(pts[:,i]) for i in range(3)]
  if n!='bowl with integral recessed drain':assert len(pts)==8 and all(len(v)==2 for v in levels) and set(map(tuple,pts))==set(itertools.product(*levels)),n
  bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0));volumes[n]=volume
 assert abs(bounds['pad'][0][1])<1e-6
 bowl=parts['bowl with integral recessed drain'];down=np.array([0.,-1.,0.])
 def support(lower,upper,pts):
  for x,z in pts:
   o=np.array([x,1.1,z]);a=ray(lower,o,down);b=ray(upper,o,down)
   if not a or not b or abs(min(a)-max(b))>1e-5:return False
  return True
 pts=[(x,z) for x in [-.10,0,.10] for z in [-.10,0,.10]]
 assert support(parts['pad'],parts['pedestal'],pts) and support(parts['pedestal'],bowl,pts)
 assert not support(np.empty((0,3,3)),bowl,pts)
 elevated=bowl+np.array([0,.03,0]);assert not support(parts['pedestal'],elevated,pts)
 # Spout base intersects rounded rim: cast vertical segments at actual footprint.
 foot=parts['spout foot'];rim=[]
 for x in [-.012,0,.012]:
  for z in [-.299,-.303]:
   o=np.array([x,1.1,z]);a=ray(bowl,o,down);b=ray(foot,o,down)
   assert a and b and min(b)<=min(a)<=max(b),(x,z,a,b)
   rim.append([x,z])
 assert not any(ray(bowl+np.array([0,-.1,0]),np.array([x,1.1,z]),down) and min(ray(bowl+np.array([0,-.1,0]),np.array([x,1.1,z]),down))<=max(ray(foot,np.array([x,1.1,z]),down)) for x,z in rim)
 cappts=[(x,z) for x in [-.012,0,.012] for z in [-.30,-.31]];assert support(foot,parts['spout cap'],cappts)
 alltri=np.concatenate(list(parts.values()));rays=[]
 for radius in [.025,.08,.15,.22,.26]:
  for i in range(16):
   a=2*np.pi*i/16;x=radius*np.cos(a);z=radius*np.sin(a);o=np.array([x,1.1,z]);h=ray(alltri,o,down);assert h and .22<min(h)<.26,(o,h)
   # Artificial horizontal lid at y=.94 blocks same ray.
   lid=np.array([[[-.32,.94,-.32],[.32,.94,-.32],[.32,.94,.32]],[[-.32,.94,-.32],[.32,.94,.32],[-.32,.94,.32]]]);assert min(ray(np.concatenate([alltri,lid]),o,down))<.2
   rays.append([x,z])
 rim_count=0
 for i in range(16):
  a=2*np.pi*i/16;x=.303*np.cos(a);z=.303*np.sin(a)
  if z<-.285 and abs(x)<.03:continue
  h=ray(alltri,np.array([x,1.1,z]),down);assert h and min(h)<.19;rim_count+=1
 return {'passed':True,'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'inventory':sorted(names),'support_graph':['ground > pad > pedestal > bowl','bowl rim > spout foot > cap'],'shell_signed_volumes':volumes,'normal_winding_vertex_triangle_samples':normal_samples,'pad_and_pedestal_distributed_samples':len(pts),'missing_specific_support_and_raised_bowl_rejected':True,'spout_rim_triangle_samples':rim,'detached_rim_rejected':True,'cavity_rays':rays,'synthetic_lid_rejected':True,'rim_samples':rim_count,'spout_footprint_excluded':'rim samples where z < -0.285 and |x| < 0.03','limitations':'Finite ray samples, not complete overlap proof, structural safety, physics, collision, function or aesthetic approval.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 try:r=verify(a.model)
 except Exception as e:
  r={'passed':False,'sha256':hashlib.sha256(a.model.read_bytes()).hexdigest(),'error':repr(e)};a.report.write_text(json.dumps(r,indent=2)+'\n');raise
 a.report.write_text(json.dumps(r,indent=2)+'\n');print('PASS',r['sha256'])
if __name__=='__main__':main()
