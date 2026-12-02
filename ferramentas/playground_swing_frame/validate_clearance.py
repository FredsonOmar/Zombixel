"""Finite clear corridors above/between seats; not swing-motion clearance."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('swing_extra_triangles',R/'ferramentas/plaza_clock_tower/roof_check.py')
A=load('swing_extra_audit',R/'ferramentas/roadside_return_point/audit.py')
def clear(triangles,samples):
 for x,y in samples:
  hits=H.ray_hits(triangles,np.array([x,y,-1.5]),np.array([0.,0.,1.]))
  if any(t<3 for t in hits):return False
 return True
def main():
 parser=argparse.ArgumentParser();parser.add_argument('model',type=Path);parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
 audit=A.RoadAudit(args.model);r=audit.run();assert r['status']=='PASS'
 parts=H.transformed_parts(audit);alltri=np.concatenate(list(parts.values()))
 # Seat midlines are between each seat's cable pair, and x=0 is between seats.
 samples=[(x,y) for x in (-1.5,-.83,0,.83,1.5) for y in (.8,1.2,1.8,2.3)]
 assert clear(alltri,samples),'Static empty corridor blocked'
 blocker=np.array([[[-1.6,.75,0],[1.6,.75,0],[1.6,2.4,0]],[[-1.6,.75,0],[1.6,2.4,0],[-1.6,2.4,0]]])
 assert not clear(np.concatenate([alltri,blocker]),samples),'Synthetic blocker accepted'
 digest=hashlib.sha256(args.model.read_bytes()).hexdigest()
 args.report.write_text(json.dumps({'passed':True,'status':'PASS','sha256':digest,'model_sha256':digest,'ray_samples':samples,'ray_origin_z':-1.5,'ray_length':3,'synthetic_blocker_rejected':True,'limitations':['Twenty finite static front-to-back corridors above/between seats only; not a full empty-volume proof, human clearance or moving swing envelope.']},indent=2)+'\n',encoding='utf-8')
 print('PASS upper/inter-seat corridors',len(samples),digest)
if __name__=='__main__':main()
