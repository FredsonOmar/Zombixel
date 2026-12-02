"""Finite triangle checks on exported transformed geometry; not structural certification."""
from pathlib import Path
import argparse,importlib.util,json,hashlib
import numpy as np
R=Path(__file__).resolve().parents[2]
def module(path):
 s=importlib.util.spec_from_file_location('checker_'+path.stem,str(path));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 audit=module(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);audit.run();h=module(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=h.transformed_parts(audit);ray=h.ray_hits
 roof=parts['solid roof'];supports=[parts[k] for k in parts if 'tapered infill' in k];down=np.array([0.,-1.,0.]);front=np.array([0.,0.,-1.]); samples=[(-2.39,1.0),(-2.39,-1.0),(2.39,1.0),(2.39,-1.0),(-2,1.39),(0,1.39),(2,1.39),(-2,-1.39),(0,-1.39),(2,-1.39)]
 def contacts(r,s):
  gaps=[]
  for x,z in samples:
   origin=np.array([x,3.5,z]);rh=ray(r,origin,down);sh=[v for q in s for v in ray(q,origin,down)]
   if not rh or not sh:return None
   gaps.append(abs(max(rh)-min(sh)))
  return gaps
 gaps=contacts(roof,supports);assert gaps and max(gaps)<.002,gaps
 raised=roof+np.array([0,.03,0]);assert max(contacts(raised,supports))>.02
 assert contacts(roof,[]) is None
 for i in range(len(supports)):
  assert contacts(roof,supports[:i]+supports[i+1:]) is None
 foundation=parts['ground foundation']; assert abs(foundation[:,:,1].min())<1e-6
 for k in ['front left','front center','front right','back wall','side wall -2.39','side wall 2.39']:
  verts=parts[k];assert abs(verts[:,:,1].min()-.2)<1e-5,(k,verts[:,:,1].min())
 for x in [-1.24,1.24]:
  door=parts['closed recessed door %.2f'%x]; o=np.array([x,1.1,2.]);hits=ray(door,o,front);assert hits and min(hits)>.65
  # Synthetic cap at facade plane must violate exactly the same depth observer.
  cap=door.copy();cap[:,:,2]+=min(hits)-.5
  assert min(ray(cap,o,front))<.51
  back=parts['vent backing %.2f'%x];o=np.array([x,2.455,2.]);b=ray(back,o,front);assert b and min(b)>.6
  facade_cap=back.copy();facade_cap[:,:,2]+=min(b)-.5
  assert min(ray(facade_cap,o,front))<.6
  louvers=np.concatenate([v for k,v in parts.items() if k.startswith('vent louver %.2f '%x)]);assert not ray(louvers,o,front)
  cap=np.concatenate([louvers,back]);assert ray(cap,o,front) and not ray(louvers,o,front)
  o2=np.array([x,2.485,2.]);assert ray(louvers,o2,front)
 # Bounds on transformed triangles: gutter intersects downpipe and downpipe rests on base.
 pipe=parts['downpipe'].reshape(-1,3);gutter=parts['gutter floor'].reshape(-1,3);ground=foundation.reshape(-1,3)
 lo=lambda v:v.min(axis=0);hi=lambda v:v.max(axis=0)
 # Float32-exported butt joints can differ by sub-micrometre rounding.
 assert np.all(hi(pipe)+1e-5>=lo(gutter)) and np.all(hi(gutter)+1e-5>=lo(pipe))
 assert np.all(hi(pipe)+1e-5>=lo(ground)) and np.all(hi(ground)+1e-5>=lo(pipe))
 assert abs(lo(pipe)[1]-hi(ground)[1])<1e-5
 # Adjacent exterior walls meet without intersecting in plan.
 side=parts['side wall 2.39'].reshape(-1,3);back=parts['back wall'].reshape(-1,3)
 assert abs(lo(side)[2]-hi(back)[2])<1e-5
 bounds=roof.reshape(-1,3);assert bounds[bounds[:,2].argmax(),1]>bounds[bounds[:,2].argmin(),1]
 report={'status':'PASS','passed':True,'sha256':hashlib.sha256(a.model.read_bytes()).hexdigest(),'roof_contact_gap_m':gaps,'roof_lift_and_all_support_removed_controls':True,'ground_foundation_and_wall_base':True,'door_recess_and_grille_slot_rays':True,'door_cap_control_rejected':True,'grille_cap_control_rejected':True,'gutter_pipe_base_bounds_contact':True,'limitations':'Finite samples; no comprehensive overlap, collision or structural certification.'};a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS',report['sha256'])
if __name__=='__main__':main()
