"""Supplement exported planter rim, closed winding and clear underside.
Finite geometric observations, not safety, load, accessibility or collision.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
T=Path(__file__).resolve().parent;R=T.parents[1]
HELPERS=['ferramentas/urban_raised_planter/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('planter_supplement',T/'test_geometry.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
def is_grounded(parts):return all(n in parts and abs(G.pods.bounds(parts[n])[0][1])<G.TOL for n in G.B if n.startswith('leg_'))
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 result={'passed':False,'sha256':sha(a.model),'verification_script_sha256':sha(Path(__file__)),'dependency_hashes':{n:sha(R/n) for n in HELPERS}}
 try:
  audit=G.pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings']
  raw,dots=G.pods.extract(audit);parts,mapping=G.match(raw);assert is_grounded(parts)
  for n in [n for n in G.B if n.startswith('leg_')]:
   assert not is_grounded({k:t for k,t in parts.items() if k!=n})
   assert not is_grounded({k:t+np.array([0,.002,0]) if k==n else t for k,t in parts.items()})
   assert not is_grounded({k:t+np.array([0,.002,0]) for k,t in parts.items()})
  for n,t in parts.items():
   edges={}
   for tri in t:
    v=[tuple(np.round(x,7)) for x in tri]
    for u,w in zip(v,v[1:]+v[:1]):
     key=tuple(sorted((u,w)));edges[key]=edges.get(key,0)+(1 if u<w else -1)
   assert all(v==0 for v in edges.values()),(n,'oriented edges')
  rim=[]
  for name in ['long_-1','long_1','short_-1','short_1']:
   lo,hi=G.B[name];center=(lo+hi)/2
   for along in [-.4,0,.4] if name.startswith('long') else [-.2,0,.2]:
    origin=[float(center[0]),.95,float(center[2])];origin[0 if name.startswith('long') else 2]+=along
    hit=G.first_hit(parts,origin,[0,-1,0],.15);assert hit and hit[1]==name and abs(.95-hit[0]-.85)<G.TOL
    assert G.first_hit({k:t for k,t in parts.items() if k!=name},origin,[0,-1,0],.15) is None
    rim.append({'piece':name,'origin':origin})
  segments=[]
  for x in [-.5,0,.5]:segments.append(([x,.25,-.5],[0,0,1],1.0))
  for z in [-.15,0,.15]:segments.append(([-1.,.25,z],[1,0,0],2.0))
  for origin,direction,length in segments:
   assert G.first_hit(parts,origin,direction,length) is None
   mid=np.array(origin)+np.array(direction)*length/2;u=np.array([.02,0,0]) if direction[2] else np.array([0,0,.02]);v=np.array([0,.02,0])
   blocker=np.array([[mid-u-v,mid+u-v,mid+2*v]])
   hit=G.first_hit({**parts,'synthetic_blocker':blocker},origin,direction,length);assert hit and hit[1]=='synthetic_blocker'
  # Removing either contact face triangle cannot shrink the nominal requirement.
  removed_faces=0
  for lower,upper,axis,sign in G.JOINTS:
   for name,direction in [(lower,sign),(upper,-sign)]:
    tri=parts[name];lo,hi=G.pods.bounds(tri);plane=(hi if direction>0 else lo)[axis]
    ns=G.pods.normals(tri);indices=np.where((np.max(np.abs(tri[:,:,axis]-plane),axis=1)<G.TOL)&(ns[:,axis]*direction>.99999))[0]
    assert len(indices)==2
    other_name=upper if name==lower else lower;other=parts[other_name]
    other_ns=G.pods.normals(other);other_faces=other[(np.max(np.abs(other[:,:,axis]-plane),axis=1)<G.TOL)&(other_ns[:,axis]*direction<-.99999)]
    keep=[i for i in range(3) if i!=axis]
    affected=[index for index in indices if sum(G.clip.projected_overlap(tri[index][:,keep],face[:,keep]) for face in other_faces)>G.interface(parts,lower,upper,axis,sign)['area_tolerance_m2']]
    assert affected,(lower,upper,name,'mutation does not affect nominal contact')
    for index in affected:
     changed=dict(parts);changed[name]=np.delete(tri,index,axis=0)
     assert G.interface(changed,lower,upper,axis,sign) is None,(lower,upper,name,'missing face accepted')
     removed_faces+=1
  result.update(passed=True,rim_first_hit_rays=rim,underside_clear_segments=[{'origin':o,'direction':d,'length_m':l} for o,d,l in segments],underside_blockers_rejected=len(segments),individual_leg_removed_lifted_and_whole_lift_controls=True,contact_face_triangle_removal_controls=removed_faces,oriented_closed_shells=len(parts),normal_winding_corner_samples=sum(len(t)*3 for t in parts.values()),limitations=['12 rim rays and six free segments are finite samples, not a human swept volume or physical certification.'])
 except Exception as e:result['error']=repr(e)
 a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',result.get('error',result['sha256']));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
