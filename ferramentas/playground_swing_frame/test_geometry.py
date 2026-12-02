"""Finite transformed-triangle contacts and full-assembly clearance."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('swing_roof',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('swing_audit',R/'ferramentas/roadside_return_point/audit.py')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('model',type=Path);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args()
 aud=A.RoadAudit(a.model);r=aud.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];p=H.transformed_parts(aud)
 def interval(t,x,z):
  hs=H.ray_hits(t,np.array([x,4.,z]),np.array([0.,-1.,0.]));return (4-max(hs),4-min(hs)) if hs else None
 def connected(t,u,x,z):
  v=interval(t,x,z);w=interval(u,x,z)
  return bool(v and w and max(v[0],w[0])<=min(v[1],w[1])+1e-5)
 joints=[]
 def check(n,m,x,z):
  assert connected(p[n],p[m],x,z),(n,m,x,z,interval(p[n],x,z),interval(p[m],x,z))
  joints.append([n,m,x,z])
 for i,x in enumerate((-2.,2.)):
  for j,z in enumerate((.82,-.82)):
   pad,foot,leg=f'Pad_{i}_{j}',f'Foot_{i}_{j}',f'Leg_{i}_{j}'
   check(pad,foot,x,z);check(foot,leg,x,z)
   moved=p[foot].copy();moved[:,:,1]+=.04;assert not connected(p[pad],moved,x,z)
   check(leg,'Top_beam',x,0.01 if j==1 else -.01)
   check(leg,f'Tie_{i}',x,.47 if j==0 else -.47)
 for i,x in enumerate((-.83,.83)):
  for j,dx in enumerate((-.29,.29)):
   xx=x+dx;c=f'Cable_{i}_{j}';h=f'Hanger_{i}_{j}';seat=f'Seat_{i}'
   check(c,seat,xx,0);check(c,h,xx,0);check(h,'Top_beam',xx,0)
   moved=p[c].copy();moved[:,:,1]+=.06;assert not connected(moved,p[seat],xx,0)
 seats=[k for k in p if k.startswith('Seat_')];assert len(seats)==2
 centers=[p[n].reshape(-1,3).mean(axis=0) for n in seats];spacing=float(abs(centers[0][0]-centers[1][0]));assert spacing>1.5
 for i,x in enumerate((-2.,2.)):
  for j,z in enumerate((.82,-.82)):
   v=interval(p[f'Pad_{i}_{j}'],x,z);assert v and abs(v[0])<1e-6
 edges=[]
 for n,t in p.items():
  e={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,6)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for k in range(3):
    v,w=vs[k],vs[(k+1)%3];e.setdefault(tuple(sorted((v,w))),[]).append(1 if v<w else -1)
  assert all(len(q)==2 and sum(q)==0 for q in e.values()),n
  assert vol>1e-9,(n,vol);edges.append({'name':n,'signed_volume':vol})
 alltri=np.concatenate(list(p.values()))
 # Empty low volume beneath seats and between supports; upward rays end below the seat.
 points=[(float(x),float(z)) for x in np.linspace(-1.5,1.5,11) for z in (-.3,0,.3)]+[(-2.,0.),(2.,0.),(-.83,-.32),(-.83,.32),(.83,-.32),(.83,.32)]
 def clear(t):
  for x,z in points:
   hs=H.ray_hits(t,np.array([x,.25,z]),np.array([0.,1.,0.]))
   if hs and min(hs)<.28:return False
  return True
 assert clear(alltri)
 blocker=np.array([[[-1.6,.4,-.4],[1.6,.4,-.4],[1.6,.4,.4]],[[-1.6,.4,-.4],[1.6,.4,.4],[-1.6,.4,.4]]]);assert not clear(np.concatenate([alltri,blocker]))
 digest=hashlib.sha256(a.model.read_bytes()).hexdigest();report={'status':'PASS','passed':True,'sha256':digest,'model_sha256':digest,'contacts':joints,'lifted_foot_rejected':True,'disconnected_cable_rejected':True,'closed_shells':edges,'seat_count':len(seats),'seat_center_spacing':spacing,'clearance_rays':len(points),'synthetic_blocker_rejected':True,'limitations':['Finite transformed surface rays and discrete shell topology, not exhaustive contact, collision, self-intersection, or safety certification.']};a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS',digest,len(joints),'contact rays')
if __name__=='__main__':main()
