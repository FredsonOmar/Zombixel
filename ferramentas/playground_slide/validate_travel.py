"""Sample deck-to-chute corridor against the entire exported assembly."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('slide_travel_triangle_helper',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('slide_travel_audit',R/'ferramentas/roadside_return_point/audit.py')
def top(tris,x,z):
 # Same two-sided Moller-Trumbore intersections, batched over triangles.
 origin=np.array([x,4.,z]);direction=np.array([0.,-1.,0.])
 e1=tris[:,1]-tris[:,0];e2=tris[:,2]-tris[:,0];pv=np.cross(direction,e2)
 det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-12
 inverse=np.zeros_like(det);inverse[ok]=1/det[ok]
 s=origin-tris[:,0];u=np.einsum('ij,ij->i',s,pv)*inverse;q=np.cross(s,e1)
 v=np.einsum('j,ij->i',direction,q)*inverse;t=np.einsum('ij,ij->i',e2,q)*inverse
 ok &= (u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)
 return float(4-t[ok].min()) if ok.any() else None
def clear(alltri,surface,samples):
 for x,z in samples:
  floor=top(surface,x,z);hit=top(alltri,x,z)
  if floor is None or hit is None or abs(floor-hit)>1e-4:return False
 return True
def main():
 parser=argparse.ArgumentParser();parser.add_argument('model',type=Path);parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
 audit=A.RoadAudit(args.model);res=audit.run();assert res['status']=='PASS';parts=H.transformed_parts(audit)
 floor=np.concatenate([parts['Deck'],parts['Chute']]);assembly=np.concatenate(list(parts.values()))
 reference=[]
 for x,z in [(-.8,0),(-.24,.2),(.7,-.25),(2.9,.2)]:
  old=H.ray_hits(assembly,np.array([x,4.,z]),np.array([0.,-1.,0.]));expected=4-min(old) if old else None
  observed=top(assembly,x,z);assert observed is not None and abs(observed-expected)<1e-8
  reference.append([x,z,observed])
 # Corridor begins within rear deck entry and ends on the lower chute runout.
 samples=[(float(x),float(z)) for x in np.linspace(-1.1,2.95,55) for z in np.linspace(-.3,.3,7)]
 assert clear(assembly,floor,samples),'Deck-to-chute corridor obstructed'
 # Separate negative controls in the previously untested deck and on the chute.
 def cap(x0,x1,height):return np.array([[[x0,height,-.35],[x1,height,-.35],[x1,height,.35]],[[x0,height,-.35],[x1,height,.35],[x0,height,.35]]])
 for name,cover in [('deck',cap(-1.05,-.4,2.2)),('chute',cap(.6,1.5,2.0))]:
  assert not clear(np.concatenate([assembly,cover]),floor,samples),('cover accepted',name)
 # Required boundary hits prove samples are not aimed outside the chute/guard assembly.
 boundary=[]
 for name,x,z in [('GuardRail_0',-.7,.52),('GuardRail_1',-.7,-.52),('Chute',1.0,.45),('Chute',1.0,-.45)]:
  h=top(parts[name],x,z);assert h is not None;boundary.append({'part':name,'x':x,'z':z,'height':h})
 digest=hashlib.sha256(args.model.read_bytes()).hexdigest()
 report={'status':'PASS','passed':True,'sha256':digest,'model_sha256':digest,'samples':len(samples),'x_range':[-1.1,2.95],'z_range':[-.3,.3],'deck_and_chute_synthetic_covers_rejected':True,'boundary_hits':boundary,'full_assembly_including_guards':True,'limitations':['385 finite vertical rays over the central 0.6m-wide deck-to-runout corridor; not the entire deck area, human swept volume, ladder approach or collision/navigation acceptance.','Not structural/safety certification or gameplay.']}
 args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('PASS deck-to-runout corridor',len(samples),digest)
if __name__=='__main__':main()
