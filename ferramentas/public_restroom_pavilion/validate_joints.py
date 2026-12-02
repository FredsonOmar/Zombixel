"""Closed solids and targeted box-joint overlaps on explicit exported pavilion."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5

def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('restroom_joint_helpers',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('restroom_joint_audit',R/'ferramentas/roadside_return_point/audit.py')

def inspect(parts):
 boxes={n:t.reshape(-1,3) for n,t in parts.items() if all(len(np.unique(np.round(t.reshape(-1,3)[:,i],5)))==2 for i in range(3))}
 overlaps=[];intentional=[]
 for i,(n,v) in enumerate(boxes.items()):
  for k,w in list(boxes.items())[i+1:]:
   size=np.minimum(v.max(0),w.max(0))-np.maximum(v.min(0),w.min(0))
   if np.all(size>TOL):
    item={'a':n,'b':k,'overlap':size.tolist()}
    if {n,k}=={'downpipe','gutter floor'}:intentional.append(item)
    else:overlaps.append(item)
 return boxes,overlaps,intentional

def main():
 parser=argparse.ArgumentParser();parser.add_argument('model',type=Path);parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
 audit=A.RoadAudit(args.model);resource=audit.run();assert resource['status']=='PASS'
 parts=H.transformed_parts(audit);boxes,overlaps,intentional=inspect(parts)
 digest=hashlib.sha256(args.model.read_bytes()).hexdigest()
 result={'passed':not overlaps,'status':'FAIL' if overlaps else 'PASS','sha256':digest,'model_sha256':digest,'axis_aligned_boxes':len(boxes),'disallowed_positive_box_overlaps':overlaps,'intentional_cosmetic_pipe_gutter_penetration':intentional,'tolerance':TOL}
 if overlaps:
  args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('FAIL overlaps',len(overlaps));return 1
 shells=[]
 for name,triangles in parts.items():
  edges={};volume=0.
  for tri in triangles:
   vertices=[tuple(np.round(v,6)) for v in tri];volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for j in range(3):
    a,b=vertices[j],vertices[(j+1)%3];edges.setdefault(tuple(sorted([a,b])),[]).append(1 if a<b else -1)
  assert all(len(e)==2 and sum(e)==0 for e in edges.values()),('closure/orientation',name)
  assert volume>1e-9,('volume',name,volume)
  shells.append({'name':name,'signed_volume':volume})
 # Negative control duplicates a real box, and must trigger the identical overlap observer.
 mutation=dict(parts);mutation['synthetic duplicated door header']=parts['door header 1.24'].copy()
 assert inspect(mutation)[1],'Duplicate box accepted'
 # Measure complete front/back/side corner contact intervals without treating roof slopes as boxes.
 corner=[]
 for sign in (-2.39,2.39):
  side=boxes['side wall %.2f'%sign]
  for label,name in [('back','back wall'),('front','front right' if sign>0 else 'front left')]:
   face=boxes[name];gap=min(abs(side[:,2].min()-face[:,2].max()),abs(side[:,2].max()-face[:,2].min()))
   assert gap<TOL;corner.append({'side':sign,'wall':name,'gap':gap})
 result.update(closed_shells=shells,corner_contacts=corner,duplicated_box_negative_rejected=True,limitations=['Box pairs are exact axis-aligned solid overlap checks only after exported vertex classification. Sloped roof/infill pair self-intersections not exhaustively tested.','Pipe deliberately intersects the gutter floor as cosmetic attachment, no real drainage hole or fluid simulation.','Closed topology and finite joints are not structural certification, collision or user appearance acceptance.'])
 args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('PASS',len(shells),'closed solids;',len(boxes),'boxes; 4 corners; no disallowed overlaps')
 return 0
if __name__=='__main__':raise SystemExit(main())
