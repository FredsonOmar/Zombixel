"""Finite triangle-ray observations of staged slide; not certification."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('slide_roof',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('slide_audit',R/'ferramentas/roadside_return_point/audit.py')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('model',type=Path);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args()
 aud=A.RoadAudit(a.model);r=aud.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];p=H.transformed_parts(aud)
 def interval(t,x,z):
  hs=H.ray_hits(t,np.array([x,4.,z]),np.array([0.,-1.,0.]));return (4-max(hs),4-min(hs)) if hs else None
 def connected(t,u,x,z):
  v=interval(t,x,z);w=interval(u,x,z)
  return bool(v and w and max(v[0],w[0])<=min(v[1],w[1])+0.0001)
 joints=[]
 def check(n,m,x,z):
  assert connected(p[n],p[m],x,z),(n,m,x,z,interval(p[n],x,z),interval(p[m],x,z))
  joints.append([n,m,x,z])
 for i,x in enumerate((-1.1,-.25)):
  for j,z in enumerate((.52,-.52)):
   pad,post,guard=f'Pad_{i}_{j}',f'Post_{i}_{j}',f'GuardPost_{i}_{j}'
   check(pad,post,x,z);check(post,'Deck',x,z);check(post,guard,x,z);check(guard,f'GuardRail_{j}',x,z)
   assert abs(interval(p[pad],x,z)[0])<1e-6
   moved=p[post].copy();moved[:,:,1]+=.1;assert not connected(p[pad],moved,x,z)
 for j,z in enumerate((.37,-.37)):
  check(f'LadderPad_{j}',f'LadderRail_{j}',-1.93,z)
  check(f'LadderRail_{j}','Deck',-1.13,z)
  for k,x in enumerate((-1.55,-1.30)):
   check(f'HandrailSupport_{j}_{k}',f'LadderRail_{j}',x,z)
   check(f'HandrailSupport_{j}_{k}',f'Handrail_{j}',x,z)
  check(f'Handrail_{j}',f'HandrailLink_{j}',-1.055,(.385,-.385)[j])
  check(f'HandrailLink_{j}',f'GuardPost_0_{j}',-1.095,(.50,-.50)[j])
  assert abs(interval(p[f'LadderPad_{j}'],-1.93,z)[0])<1e-6
  for i,t in enumerate((.16,.32,.48,.64,.80)):
   x=-1.93+.81*t;check(f'LadderRail_{j}',f'Rung_{i}',x,z)
   moved=p[f'Rung_{i}'].copy();moved[:,:,1]+=.15;assert not connected(p[f'LadderRail_{j}'],moved,x,z)
  check(f'RunoutPad_{j}',f'RunoutFoot_{j}',2.83,(.48,-.48)[j]);check(f'RunoutFoot_{j}','Chute',2.83,(.45,-.45)[j])
 check('Deck','Chute',-.24,0)
 moved_chute=p['Chute'].copy();moved_chute[:,:,1]+=.4;assert not connected(p['Deck'],moved_chute,-.24,0)
 edges=[]
 for n,t in p.items():
  e={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,6)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for k in range(3):
    v,w=vs[k],vs[(k+1)%3];e.setdefault(tuple(sorted((v,w))),[]).append(1 if v<w else -1)
  assert all(len(q)==2 and sum(q)==0 for q in e.values()),n
  assert vol>1e-9,(n,vol);edges.append({'name':n,'signed_volume':vol})
 alltri=np.concatenate(list(p.values()));xs=np.linspace(-.15,2.95,27);zs=(-.3,-.15,0,.15,.3)
 def top(t,x,z):
  hit=H.ray_hits(t,np.array([x,4.,z]),np.array([0.,-1.,0.]));return 4-min(hit) if hit else None
 def clear(t):
  for x in xs:
   for z in zs:
    h=top(p['Chute'],x,z);hh=top(t,x,z)
    if h is None or hh is None or abs(h-hh)>0.0001:return False
  return True
 assert clear(alltri)
 blocker=np.array([[[.8,2.,-.4],[1.2,2.,-.4],[1.2,2.,.4]],[[.8,2.,-.4],[1.2,2.,.4],[.8,2.,.4]]]);assert not clear(np.concatenate([alltri,blocker]))
 hs=[top(p['Chute'],x,0) for x in xs];assert all(a>=b-1e-6 for a,b in zip(hs,hs[1:]));slope=(hs[-2]-hs[-1])/(xs[-1]-xs[-2]);assert 0<=slope<.2
 for x in xs:
  for z in (-.45,.45):
   assert top(p['Chute'],x,z)-top(p['Chute'],x,0)>.20,(x,z)
 digest=hashlib.sha256(a.model.read_bytes()).hexdigest();report={'status':'PASS','passed':True,'sha256':digest,'model_sha256':digest,'contacts':joints,'lifted_post_rejected':True,'disconnected_rung_rejected':True,'closed_shells':edges,'clearance_rays':len(xs)*len(zs),'synthetic_blocker_rejected':True,'lower_runout_slope':slope,'limitations':['Finite transformed surface rays and discrete shell topology, not exhaustive contact, collision, self-intersection, or safety certification.']};a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS',digest,len(joints),'contact rays')
if __name__=='__main__':main()
