"""Partial triangle-based staging probe. Not a publication gate."""
import json, hashlib, importlib.util
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
claim=json.loads((R/'ferramentas/open_vehicle_wash_bay/ownership.json').read_text(encoding='utf8'))
assert claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['asset_id']=='open_vehicle_wash_bay' and claim['status']=='reserved'
p=R/'output/open-vehicle-wash-bay/run1/baia_lavagem_corrected.glb'
s=importlib.util.spec_from_file_location('road',R/'ferramentas/roadside_return_point/audit.py'); mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod)
a=mod.RoadAudit(p); a.run(); doc=a.doc
objects={}
def walk(i,parent):
 n=doc['nodes'][i]
 if 'matrix' in n: m=np.array(n['matrix']).reshape((4,4),order='F')
 else:
  x,y,z,w=n.get('rotation',[0,0,0,1]); m=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1.]]) @ np.diag([*n.get('scale',[1,1,1]),1]);m[:3,3]=n.get('translation',[0,0,0])
 world=parent@m
 if 'mesh' in n:
  triangles=[]
  for prim in doc['meshes'][n['mesh']]['primitives']:
   assert prim.get('mode',4)==4
   v=np.asarray(a.accessor(prim['attributes']['POSITION'])[1],float);v=(np.c_[v,np.ones(len(v))]@world.T)[:,:3]
   ids=np.asarray(a.accessor(prim['indices'])[1],int).reshape(-1,3)
   triangles.extend(v[ids])
  objects[n['name']]=np.asarray(triangles)
 for j in n.get('children',[]):walk(j,world)
for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
def ray(tris,x,z):
 # Vertical infinite-line intersection via barycentric projection, retaining triangle surface heights.
 if not len(tris):return []
 q=tris[:,:,[0,2]];u=q[:,1]-q[:,0];v=q[:,2]-q[:,0];d=np.array([x,z])-q[:,0];det=u[:,0]*v[:,1]-u[:,1]*v[:,0];valid=np.abs(det)>1e-12
 det=np.where(valid,det,1);b=(d[:,0]*v[:,1]-d[:,1]*v[:,0])/det;c=(u[:,0]*d[:,1]-u[:,1]*d[:,0])/det;valid &= (b>=-1e-9)&(c>=-1e-9)&(b+c<=1+1e-9)
 return list((tris[:,0,1]+b*(tris[:,1,1]-tris[:,0,1])+c*(tris[:,2,1]-tris[:,0,1]))[valid])
def alltri(o):return np.concatenate(list(o.values()))
def checks(o):
 t=alltri(o); results={}
 # 60 midpoints between bars: actual full scene triangles, from just above grate to bottom.
 gaps=[]
 for i in range(60):
  z=3.78-(i+.5)*.126
  for x in (-.12,0,.12):
   hits=ray(t,x,z);between=[h for h in hits if -.165<h<.05];floor=[h for h in hits if -.171<h<-.169]
   gaps.append(not between and bool(floor))
 results['grate_180_gap_rays_full_scene']=all(gaps)
 # Slope sampled away from all wall and metal objects, relative height must increase toward sides.
 slopes=[]
 for sign in (-1,1):
  for z in (-2.5,1.5,3.3):
   heights=[]
   for x in (.4,1.2,2.2):
    hits=ray(t,sign*x,z);heights.append(max(hits) if hits else -100)
   slopes.append(heights[0]<heights[1]<heights[2] and heights[0]>0)
 results['slopes_6_profiles']=all(slopes)
 # Foot, wall and coping contacts sampled against actual distinct support triangles.
 contacts=[]
 for sign in (-1,1):
  slab=o['Sloped slab '+str(sign)]; wall=o['Splash wall '+str(sign)];cop=o['Coping '+str(sign)];foot=o['Upright foot '+str(sign)]
  for z in (-2.,0.,2.):
   x=sign*2.62
   contacts.append(bool(ray(slab,x,z)) and min(ray(wall,x,z))<=max(ray(slab,x,z))+1e-5)
   contacts.append(bool(ray(cop,x,z)) and -0.021 < min(ray(cop,x,z))-max(ray(wall,x,z)) < 1e-5)  # intentional 20 mm overlap, not a permitted gap
  x=sign*2.62; z=0.013
  contacts.append(abs(min(ray(foot,x,z))-max(ray(cop,x,z)))<1e-5)
 results['wall_coping_foot_14_contacts']=all(contacts)
 return results
base=checks(objects)
controls={}
# Remove floor; the gap check must detect absent support even though no obstruction exists.
o=dict(objects);o.pop('Channel recessed bottom');controls['floor_removed']=not checks(o)['grate_180_gap_rays_full_scene']
# Fill channel gap using a copied actual bar translated into gap.
o=dict(objects);o['synthetic_gap_blocker']=objects['Drain transverse bar 00']+np.array([0,0,-.063]);controls['gap_blocked']=not checks(o)['grate_180_gap_rays_full_scene']
# Lift wall without modifying support, checking actual triangles.
o=dict(objects);o['Splash wall 1']=o['Splash wall 1']+np.array([0,.05,0]);controls['wall_lifted']=not checks(o)['wall_coping_foot_14_contacts']
report={'status':'PARTIAL_NOT_PUBLICATION_READY','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'geometry_coordinate':'glTF Y-up; transformed triangles','results':base,'negative_controls_detected':controls,'limitations':['Finite samples, not structural or collision certification.','No tests yet for all bar-to-rail support, upright/crosshead/boom contacts, hose continuity/hanger, open end passage, or missing surfaces that preserve AABB.','No rerender, publication or launcher verification performed by this probe.']}
out=R/'output/open-vehicle-wash-bay/geometry-probe-partial.json';out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))
