"""Supplemental current-GLB support coverage and all component-pair exclusion.
The bowl/rim spout is the sole named intended mating intersection. No claim of
exhaustive within-bowl self-intersection, structural safety or engine acceptance.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,itertools,json
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5
HELPERS=['ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 s=importlib.util.spec_from_file_location('fountain_supp_'+p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def clip(poly,axis,value,sign,tol=1e-10):
 if not len(poly):return np.empty((0,3))
 result=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  da=sign*(a[axis]-value);db=sign*(b[axis]-value);ina=da>=-tol;inb=db>=-tol
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(da/(da-db)))
 return np.array(result) if result else np.empty((0,3))

def area3(poly):
 if len(poly)<3:return 0.
 return float(sum(np.linalg.norm(np.cross(poly[i]-poly[0],poly[i+1]-poly[0]))/2 for i in range(1,len(poly)-1)))

def cross2(a,b):return float(a[0]*b[1]-a[1]*b[0])
def projected_overlap(subject,clipper):
 # Clip a projected polygon against a CCW convex triangle/polygon.
 subject=np.asarray(subject,float);clipper=np.asarray(clipper,float)
 winding=sum(cross2(clipper[(i+1)%len(clipper)]-clipper[i],clipper[(i+2)%len(clipper)]-clipper[(i+1)%len(clipper)]) for i in range(len(clipper)))
 if winding<0:clipper=clipper[::-1]
 for a,b in zip(clipper,np.roll(clipper,-1,axis=0)):
  if not len(subject):return 0.
  edge=b-a;out=[]
  for p,q in zip(subject,np.roll(subject,-1,axis=0)):
   dp=cross2(edge,p-a);dq=cross2(edge,q-a);ip=dp>=-1e-12;iq=dq>=-1e-12
   if ip:out.append(p)
   if ip!=iq:out.append(p+(q-p)*dp/(dp-dq))
  subject=np.asarray(out)
 if len(subject)<3:return 0.
 return float(abs(sum(cross2(subject[i],subject[(i+1)%len(subject)]) for i in range(len(subject))))/2)

def normal(t):
 n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return n/np.linalg.norm(n,axis=1)[:,None]
def bounds(t):
 v=t.reshape(-1,3);return v.min(0),v.max(0)
def plane_faces(t,height,up):
 n=normal(t);return t[(np.max(np.abs(t[:,:,1]-height),axis=1)<=TOL)&(n[:,1]*up>.99999)]

def coverage(parts,lower,upper,footprint):
 if lower not in parts or upper not in parts:return None
 low=parts[lower];high=parts[upper];height=bounds(low)[1][1]
 if abs(bounds(high)[0][1]-height)>TOL:return None
 L=plane_faces(low,height,1);U=plane_faces(high,height,-1)
 if not len(L) or not len(U):return None
 region=L if footprint=='lower' else U
 expected=sum(area3(t) for t in region)
 covered=sum(projected_overlap(u[:,[0,2]],l[:,[0,2]]) for u in U for l in L)
 # Convert the declared positional tolerance into area at the footprint edge.
 # Exported touching edges can differ by FLOAT rounding; keep raw residuals.
 edges={}
 for tri in region:
  for a,b in zip(tri,np.roll(tri,-1,axis=0)):
   key=tuple(sorted([tuple(np.round(a,7)),tuple(np.round(b,7))]));edges.setdefault(key,[]).append(float(np.linalg.norm(a-b)))
 perimeter=sum(lengths[0] for lengths in edges.values() if len(lengths)==1)
 area_tolerance=max(1e-10,perimeter*TOL)
 if abs(expected-covered)>area_tolerance:return None
 return {'lower':lower,'upper':upper,'footprint':footprint,'plane_y':float(height),'expected_area_m2':expected,'covered_area_m2':covered,'area_residual_m2':expected-covered,'area_tolerance_from_edge_m2':area_tolerance,'gap_m':float(bounds(high)[0][1]-height)}

def rim_intersections(parts):
 if 'bowl with integral recessed drain' not in parts or 'spout foot' not in parts:return []
 lo,hi=bounds(parts['spout foot']);result=[]
 for triangle in parts['bowl with integral recessed drain']:
  p=triangle.copy()
  for axis in range(3):p=clip(p,axis,lo[axis],1);p=clip(p,axis,hi[axis],-1)
  if area3(p)>1e-12:result.append(p)
 return result

def same_facing_overlap(A,B):
 na=normal(A);nb=normal(B);result=[]
 for i,tri in enumerate(A):
  candidates=np.where(nb@na[i]>1-1e-8)[0]
  for j in candidates:
   other=B[j]
   if np.max(np.abs((other-tri[0])@na[i]))>TOL:continue
   axis=int(np.argmax(np.abs(na[i])));keep=[k for k in range(3) if k!=axis]
   area=projected_overlap(tri[:,keep],other[:,keep])
   if area>1e-9:result.append({'triangle_a':i,'triangle_b':int(j),'projected_area_m2':area})
 return result

def verify(parts):
 required={'pad','pedestal','bowl with integral recessed drain','spout foot','spout cap'}
 assert set(parts)==required
 assert abs(bounds(parts['pad'])[0][1])<TOL,'pad above/below ground datum'
 graph=[('pad','pedestal','upper'),('pedestal','bowl with integral recessed drain','lower'),('spout foot','spout cap','lower')]
 contacts=[]
 for lower,upper,footprint in graph:
  c=coverage(parts,lower,upper,footprint);assert c,(lower,upper,'coverage')
  for offset in (.03,-.03):
   changed=dict(parts);changed[upper]=parts[upper]+np.array([0.,offset,0.]);assert coverage(changed,lower,upper,footprint) is None,(upper,offset)
  changed=dict(parts);del changed[lower];assert coverage(changed,lower,upper,footprint) is None
  contacts.append(c)
 patches=rim_intersections(parts);assert patches,'spout does not intersect actual curved rim'
 for offset in (.1,-.2):
  changed=dict(parts);changed['spout foot']=parts['spout foot']+np.array([0.,offset,0.]);assert not rim_intersections(changed),('detached spout',offset)
 changed=dict(parts);del changed['bowl with integral recessed drain'];assert not rim_intersections(changed)
 intersections=[];separated=[];coplanar=[]
 intended=frozenset(['bowl with integral recessed drain','spout foot'])
 for a,b in itertools.combinations(sorted(parts),2):
  alo,ahi=bounds(parts[a]);blo,bhi=bounds(parts[b]);depth=np.minimum(ahi,bhi)-np.maximum(alo,blo)
  if np.all(depth>TOL):
   assert frozenset([a,b])==intended,('unexpected pair overlap',a,b,depth)
   intersections.append({'a':a,'b':b,'raw_aabb_positive_extents':depth.tolist(),'clipped_bowl_surface_patches':len(patches),'surface_area_inside_spout_m2':sum(area3(p) for p in patches),'status':'intentional cosmetic rim attachment; not hydraulic or mechanical design'})
  else:separated.append({'a':a,'b':b,'minimum_separating_depth_m':float(depth.min())})
  bad=same_facing_overlap(parts[a],parts[b]);assert not bad,('same-facing exterior coplanarity',a,b,bad)
  coplanar.append([a,b])
 assert len(intersections)==1 and len(separated)==9
 # Same intersection observer rejects the duplicate real component.
 clone=dict(parts);clone['spout cap duplicate']=parts['spout cap'].copy()
 assert same_facing_overlap(parts['spout cap'],clone['spout cap duplicate'])
 elevated={n:t+np.array([0.,.03,0.]) for n,t in parts.items()};assert abs(bounds(elevated['pad'])[0][1])>TOL
 return {'support_coverage':contacts,'curved_rim_mating':intersections,'component_pairs_separated_or_opposite_contact':separated,'same_facing_coplanar_pairs_checked':coplanar,'removed_support_and_raised_buried_controls':True,'removed_bowl_and_detached_spout_controls':True,'whole_assembly_elevated_ground_control':True,'duplicated_cap_same_observer_rejected':True,'tolerance_m':TOL,'limitations':['Three planar support interfaces covered over explicit footprint; bowl overhang beyond pedestal is intentional, not a load calculation.','All ten distinct component pairs covered by separating axis or one specifically named actual curved-surface mating intersection.','No exhaustive within-bowl self-intersection audit, structural, hydraulic, health, accessibility, collision or native engine acceptance.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=sha(a.model)
 try:
  audit=load(R/HELPERS[0]).RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings']
  H=load(R/HELPERS[2]);parts=H.transformed_parts(audit);result=verify(parts)
  result.update(passed=True,sha256=digest,verification_script_sha256=sha(Path(__file__)),dependency_hashes={name:sha(R/name) for name in HELPERS})
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n',encoding='utf8');raise
 a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('PASS support coverage + all10componentpairs',digest)
if __name__=='__main__':main()
