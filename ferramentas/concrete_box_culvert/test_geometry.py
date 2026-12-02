"""Finite tests on the complete transformed GLB; no structural certification."""
import sys, importlib.util, json, collections
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'ferramentas/neighborhood_garage_row'))
s=importlib.util.spec_from_file_location('contacts',R/'ferramentas/neighborhood_garage_row/test_roof_contacts.py'); c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
p=Path(sys.argv[1]); meshes=c.triangles(p)
# Weld split render vertices by position and require each directed edge paired oppositely.
volumes={}
for name,faces in meshes.items():
 edges=collections.Counter(); volume=0.
 for a,b,d in faces:
  volume+=np.dot(a,np.cross(b,d))/6
  v=[tuple(np.round(x,5)) for x in (a,b,d)]
  for u,w in zip(v,v[1:]+v[:1]): edges[(u,w)]+=1
 assert all(n==1 and edges[(w,u)]==1 for (u,w),n in edges.items()),name
 assert volume>1e-7,(name,volume)
 volumes[name]=volume
# Heights utility casts along Y; permute to cast the longitudinal glTF Z axis.
def longitudinal(f,x,y): return c.heights(f[:,:,[0,2,1]],x,y)
allfaces=np.concatenate(list(meshes.values()))
samples=[(x,y) for x in np.linspace(-1.45,1.45,9) for y in np.linspace(.42,2.18,7)]
assert all(not longitudinal(allfaces,x,y) for x,y in samples)
# A synthetic closed lid in the center must be detected for every same ray.
lid=np.array([[[-2,0.3,0],[2,0.3,0],[2,2.3,0]],[[-2,.3,0],[2,2.3,0],[-2,2.3,0]]],float)
assert all(longitudinal(np.concatenate((allfaces,lid)),x,y) for x,y in samples)
# Headwall pier feet and lintels; barrel wall, deck and parapet bear on concrete.
contacts=[]
for name,faces in meshes.items():
 if name.startswith('Headwall pier'):
  center=faces.mean(axis=(0,1)); footing=[v for k,v in meshes.items() if k.startswith('Headwall footing') and np.linalg.norm(v.mean(axis=(0,1))[[0,2]]-center[[0,2]])<.01][0]
  a=c.heights(faces,center[0],center[2]);b=c.heights(footing,center[0],center[2]);assert abs(min(a)-max(b))<1e-5;contacts.append(name)
 if name.startswith('Parapet'):
  center=faces.mean(axis=(0,1));a=c.heights(faces,center[0],center[2]);b=c.heights(meshes['Deck'],center[0],center[2]);assert abs(min(a)-max(b))<1e-5;contacts.append(name)
# Wingwalls penetrate their footings and are contained along their centerline.
for name,faces in meshes.items():
 if name.startswith('Wingwall'):
  suffix=name[len('Wingwall'):]; foot=meshes['Wing footing'+suffix]
  v=np.unique(faces.reshape(-1,3)[:,[0,2]],axis=0)
  center=v.mean(axis=0); _,_,axes=np.linalg.svd(v-center,full_matrices=False)
  along=(v-center)@axes[0]; half=max(abs(along))
  for alpha in (-.7,-.35,0,.35,.7):
   x,z=center+axes[0]*half*alpha
   h=c.heights(foot,x,z); assert h and max(h)>=.299
  assert abs(faces[:,:,1].min())<1e-5 and abs(foot[:,:,1].min())<1e-5;contacts.append(name)
for z in (-2.62,2.62):
 for x in (-2.07,2.07):
  pier=next(v for k,v in meshes.items() if k.startswith('Headwall pier') and abs(v.mean(axis=(0,1))[0]-x)<.01 and abs(v.mean(axis=(0,1))[2]-z)<.01)
  lintel=next(v for k,v in meshes.items() if k.startswith('Headwall lintel') and abs(v.mean(axis=(0,1))[2]-z)<.01)
  assert abs(max(c.heights(pier,x,z))-min(c.heights(lintel,x,z)))<1e-5
for x in (-1.75,1.75):
 wall=next(v for k,v in meshes.items() if k.startswith('Barrel wall') and abs(v.mean(axis=(0,1))[0]-x)<.01)
 for z in (-2,0,2):
  assert abs(max(c.heights(wall,x,z))-min(c.heights(meshes['Deck'],x,z)))<1e-5
  assert abs(min(c.heights(wall,x,z))-max(c.heights(meshes['Invert'],x,z)))<1e-5
for name in ('Transition apron','Transition apron.001','Invert'):
 assert abs(meshes[name][:,:,1].min())<1e-5
for z in (-2.5,2.5):
 apron=next(v for k,v in meshes.items() if k.startswith('Transition apron') and abs(v.mean(axis=(0,1))[2]-z)<.31)
 for x in (-1,0,1):
  assert abs(max(c.heights(apron,x,z))-max(c.heights(meshes['Invert'],x,z)))<1e-5
result={'model':str(p),'closed_positive_winding_solids':len(volumes),'passage_rays':len(samples),'negative_control_lid_hits':len(samples),'support_checks':contacts,'limits':'finite samples, intersections and ground-plane bearing; no physics certification'}
print(json.dumps(result,indent=2))
