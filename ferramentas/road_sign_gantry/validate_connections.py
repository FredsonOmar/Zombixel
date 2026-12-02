"""Supplement resource checks with real exported support triangles and member endpoints."""
from pathlib import Path
import hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'output/road-sign-gantry'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('gantry_connections_geometry',R/'ferramentas/road_sign_gantry/test_geometry.py')
def main():
 p=O/'corrected.glb';a=G.A.RoadAudit(p);r=a.run();assert r['status']=='PASS';parts=G.H.transformed_parts(a)
 support=[]
 for i in range(2):
  for lower,upper in [('Pad','Footplate'),('Footplate','Post')]:
   lo=parts[lower+str(i)];up=parts[upper+str(i)];l,h=G.bounds(lo);ul,uh=G.bounds(up)
   assert abs(h[1]-ul[1])<1e-5
   for dx,dz in [(0,0),(-.05,-.05),(.05,.05)]:
    origin=np.array([(ul[0]+uh[0])/2+dx,h[1]+.002,(ul[2]+uh[2])/2+dz]);direction=np.array([0.,-1.,0.])
    lh=G.H.ray_hits(lo,origin,direction);uph=G.H.ray_hits(up,origin,direction)
    assert lh and uph and abs(min(lh)-min(uph))<1e-5
    support.append({'joint':lower+str(i)+'/'+upper+str(i),'gap':abs(min(lh)-min(uph))})
 ends=[]
 # Derive centerline of each actual slender oriented closed web solid using PCA.
 for name,tri in parts.items():
  if not name.startswith('Web'):continue
  vertices=np.unique(np.round(tri.reshape(-1,3),7),axis=0);center=vertices.mean(axis=0)
  vals,vectors=np.linalg.eigh(np.cov(vertices.T));axis=vectors[:,-1];projections=(vertices-center)@axis
  row=int(name[3]);endpoints=[center+axis*projections.min(),center+axis*projections.max()]
  for endpoint in endpoints:
   chord_index=0 if endpoint[1]<4.67 else 1;chord=parts[f'Chord{row}_{chord_index}']
   direction=endpoint-center;length=np.linalg.norm(direction);direction/=length
   hits=G.H.ray_hits(chord,center,direction)
   assert hits and min(hits)<=length+1e-5,(name,'end not seated',endpoint,hits,length)
   ends.append({'web':name,'chord':f'Chord{row}_{chord_index}','ray_hit_before_end':min(hits),'half_length':length})
 shells=[]
 for name,triangles in parts.items():
  edges={};volume=0.
  for tri in triangles:
   vs=[tuple(np.round(v,6)) for v in tri];volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for k in range(3):
    u,v=vs[k],vs[(k+1)%3];edges.setdefault(tuple(sorted([u,v])),[]).append(1 if u<v else -1)
  assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('closed winding',name)
  assert volume>1e-8,(name,volume)
  shells.append({'name':name,'volume':volume})
 result={'status':'PASS','model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'support_triangle_samples':support,'web_endpoint_intersections':ends,'closed_positive_solids':shells,'weld_grid':1e-6,'limitations':['Finite support rays and endpoint intersections only; no exhaustive member joint intersections, fabrication or structural certification.','Intentional member penetration at metal joins is not a butt-joint/no-overlap claim.']}
 (O/'connection-check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('PASS',len(support),'support triangle samples,',len(ends),'web ends,',len(shells),'closed solids')
if __name__=='__main__':main()
