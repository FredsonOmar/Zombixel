"""Supplement for proved axis boxes: positional coplanar edge tolerance."""
from pathlib import Path
import argparse,hashlib,importlib.util,itertools,json
import numpy as np
T=Path(__file__).resolve().parent;R=T.parents[1]
HELPERS=['ferramentas/public_notice_board/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('noticeboard_supp',T/'test_geometry.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
def coplanar(A,B):
 # Caller proves both are complete axis-aligned boxes first. Reject same-facing
 # planar overlap if both projected widths exceed position tolerance.
 alo,ahi=G.pods.bounds(A);blo,bhi=G.pods.bounds(B);bad=[]
 for axis in range(3):
  keep=[i for i in range(3) if i!=axis]
  widths=np.minimum(ahi[keep],bhi[keep])-np.maximum(alo[keep],blo[keep])
  for sign in [0,1]:
   if abs([alo,ahi][sign][axis]-[blo,bhi][sign][axis])<=G.TOL and np.all(widths>G.TOL):bad.append({'axis':axis,'side':sign,'projected_widths':widths.tolist()})
 return bad

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 result={'passed':False,'sha256':sha(a.model),'verification_script_sha256':sha(Path(__file__)),'dependency_hashes':{n:sha(R/n) for n in HELPERS}}
 try:
  audit=G.pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings']
  raw,dots=G.pods.extract(audit);parts,mapping=G.match(raw);pairs=[];controls=[]
  for name,t in parts.items():
   G.shower.box_proof(t);edges={}
   for tri in t:
    v=[tuple(np.round(p,7)) for p in tri]
    for u,w in zip(v,v[1:]+v[:1]):
     key=tuple(sorted((u,w)));edges[key]=edges.get(key,0)+(1 if u<w else -1)
   assert all(v==0 for v in edges.values()),name
   assert coplanar(t,t);assert coplanar(t,t+np.array([.02,0,0]));controls.extend([name+':duplicated',name+':partial_overlap'])
  for u,v in itertools.combinations(parts,2):
   assert not coplanar(parts[u],parts[v]),(u,v)
   pairs.append([u,v])
  def ground(p):return all(n in p and abs(G.pods.bounds(p[n])[0][1])<G.TOL for n in ['pad_-1','pad_1'])
  assert ground(parts)
  for n in ['pad_-1','pad_1']:
   assert not ground({k:t for k,t in parts.items() if k!=n})
   assert not ground({k:t+np.array([0,.002,0]) if k==n else t for k,t in parts.items()})
  assert not ground({k:t+np.array([0,.002,0]) for k,t in parts.items()})
  result.update(passed=True,proved_box_coplanar_pairs=pairs,duplicate_partial_same_observer_controls=controls,closed_oriented_shells=len(parts),normal_winding_corners=sum(len(t)*3 for t in parts.values()),pad_specific_removed_lifted_whole_lift_controls=True,limitations=['Box overlap tolerances are positional 1e-5m along plane and projected edges, not a universal small-area exemption.','Original finite ray/coverage gates remain required. No structural, safety or runtime certification.'])
 except Exception as e:result['error']=repr(e)
 a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',result.get('error',result['sha256']));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
