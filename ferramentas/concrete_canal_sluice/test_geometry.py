"""Full transformed-export shell, joint and finite clearance validation."""
from pathlib import Path
import hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'output/concrete-canal-sluice';TOL=1e-5
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('sluice_roof',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('sluice_audit',R/'ferramentas/roadside_return_point/audit.py')
def bounds(t):
 p=t.reshape(-1,3);return p.min(axis=0),p.max(axis=0)
def joint(parts,a,b):
 # Axis-aligned component interface bounding boxes; actual triangle ray is used where flat contact is present.
 lo,hi=bounds(parts[a]);ll,hh=bounds(parts[b]);delta=np.maximum(np.maximum(lo-hh,ll-hi),0)
 assert np.max(delta)<TOL,(a,b,delta)
 return {'a':a,'b':b,'aabb_gap':float(np.max(delta))}
def ray_joint(ta,tb):
 la,ha=bounds(ta);lb,hb=bounds(tb)
 for axis in range(3):
  others=[i for i in range(3) if i!=axis]; lo=np.maximum(la,lb);hi=np.minimum(ha,hb)
  if any(hi[i]-lo[i]<-TOL for i in others):continue
  origin=np.zeros(3);origin[axis]=min(la[axis],lb[axis])-1
  for i in others:origin[i]=(lo[i]+hi[i])/2
  d=np.zeros(3);d[axis]=1
  aa=H.ray_hits(ta,origin,d);bb=H.ray_hits(tb,origin,d)
  if aa and bb and max(min(aa),min(bb)) <= min(max(aa),max(bb))+TOL:return True
 return False
def main():
 model=O/'corrected.glb';a=A.RoadAudit(model);r=a.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];p=H.transformed_parts(a)
 shells=[]
 for name,t in p.items():
  edges={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,6)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for i in range(3):
    v,w=vs[i],vs[(i+1)%3];edges.setdefault(tuple(sorted((v,w))),[]).append(1 if v<w else -1)
  assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('shell',name);assert vol>1e-9,(name,vol);shells.append({'name':name,'volume':vol,'edges':len(edges)})
 joints=[]
 for s in ('Left','Right'):
  for a,b in [('Bed','Wall_'+s),('Wall_'+s,'Cap_'+s),('Cap_'+s,'Frame_post_'+s),('Frame_post_'+s,'Crosshead'),('Frame_post_'+s,'Gate_guide_'+s),('Gate_guide_'+s,'Gate')]:joints.append(joint(p,a,b))
 for a,b in [('Gate','Screw'),('Screw','Crosshead'),('Screw','Wheel_hub'),('Wheel_hub','Wheel_rim'),('Wheel_rim','Handle')]:
  if (a,b)==('Wheel_hub','Wheel_rim'):continue
  joints.append(joint(p,a,b))
 for i in range(4):
  joints.append(joint(p,'Wheel_spoke_%d'%i,'Wheel_hub'));joints.append(joint(p,'Wheel_spoke_%d'%i,'Wheel_rim'))
 raychecks=[]
 for j in joints:
  a,b=j['a'],j['b'];ok=ray_joint(p[a],p[b]);raychecks.append({'a':a,'b':b,'triangle_ray_contact':ok})
  assert ok,(a,b,'triangle ray missed')
 assert not ray_joint(p['Wall_Left'],p['Cap_Left']+np.array([0,.02,0]))
 alltris=np.concatenate(list(p.values()))
 # Vertical rays from above channel, excluding wheel and frame zone; stop before bed.
 def clear(tris,orig,vec,length):return not any(x<length for x in H.ray_hits(tris,np.array(orig,float),np.array(vec,float)))
 top=[(x,3.4,z) for x in (-2.,-1.,1.,2.) for z in (-.65,0,.65)]
 low=[(-2.6,y,z) for y in (.45,.7,1.0,1.25) for z in (-.55,0,.55)]
 assert all(clear(alltris,v,(0,-1,0),3.0) for v in top)
 assert all(clear(alltris,v,(1,0,0),5.2) for v in low)
 # Add synthetic finite cover/blocker triangles and require same observer rejection.
 cover=np.array([[[-2.4,2.9,-.8],[2.4,2.9,-.8],[2.4,2.9,.8]],[[-2.4,2.9,-.8],[2.4,2.9,.8],[-2.4,2.9,.8]]])
 blocker=np.array([[[0,.31,-.8],[0,1.3,-.8],[0,1.3,.8]],[[0,.31,-.8],[0,1.3,.8],[0,.31,.8]]])
 assert not all(clear(np.concatenate((alltris,cover)),v,(0,-1,0),3.0) for v in top)
 assert not all(clear(np.concatenate((alltris,blocker)),v,(1,0,0),5.2) for v in low)
 report={'status':'PASS','model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'closed_shells':shells,'joints_aabb_contact':joints,'triangle_ray_contact':raychecks,'lifted_cap_rejected':True,'open_top_rays':len(top),'under_gate_rays':len(low),'synthetic_cover_rejected':True,'synthetic_blocker_rejected':True,'limitations':['Joints use AABB proximity and sampled triangle rays, not exhaustive contact; finite clearance samples, not exhaustive.','No self-intersection, hydraulic, structural, collision or engine verification.']}
 (O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('PASS',len(shells),'closed shells',len(joints),'bounding contact checks',len(top),len(low),'clearance rays')
if __name__=='__main__':main()
