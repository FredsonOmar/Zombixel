"""Exported triangle closure, riding profile, support and sampled clearance."""
from pathlib import Path
import hashlib,importlib.util,json,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'output/concrete-skate-halfpipe'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('halfpipe_roof',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('halfpipe_audit',R/'ferramentas/roadside_return_point/audit.py')
def hits(t,x,z):
 o=np.array([x,5.,z]);d=np.array([0.,-1.,0.]);e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];p=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,p);ok=np.abs(det)>1e-12;inv=np.zeros_like(det);inv[ok]=1/det[ok];s=o-t[:,0];u=np.einsum('ij,ij->i',s,p)*inv;q=np.cross(s,e1);v=q[:,1]*-inv;dist=np.einsum('ij,ij->i',e2,q)*inv;ok &= (u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(dist>=0);return sorted((5-dist[ok]).tolist(),reverse=True)
def main(model=None,report_path=None):
 model=Path(model) if model is not None else O/'corrected.glb';audit=A.RoadAudit(model);r=audit.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];parts=H.transformed_parts(audit);body=parts['Concrete_body'];shells=[]
 for name,t in parts.items():
  edges={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,6)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for i in range(3):
    v,w=vs[i],vs[(i+1)%3];edges.setdefault(tuple(sorted((v,w))),[]).append(1 if v<w else -1)
  assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('shell',name);assert vol>1e-9,(name,vol);shells.append({'name':name,'volume':vol,'edges':len(edges)})
 alltri=np.concatenate(list(parts.values()));xs=np.linspace(-3.3,3.3,45);zs=np.linspace(-1.8,1.8,7);profile=[]
 # The intentional coping overhang is checked as a support, not as free sky.
 # Derive interior clearance boundary from actual exported coping footprint.
 left=parts['Coping_Left'].reshape(-1,3);right=parts['Coping_Right'].reshape(-1,3)
 clear_bounds=[float(left[:,0].max()+.01),float(right[:,0].min()-.01)]
 clear_xs=np.linspace(*clear_bounds,45)
 def clear(tris):
  for x in clear_xs:
   for z in zs:
    b=hits(body,x,z);a=hits(tris,x,z)
    if not b or not a or abs(a[0]-b[0])>1e-5:return False
  return True
 assert clear(alltri)
 for x in xs:
  h=hits(body,x,0);assert len(h)>=2 and abs(h[-1])<1e-6;profile.append(h[0])
 center=[profile[i] for i,x in enumerate(xs) if abs(x)<1.05];assert max(center)-min(center)<1e-6
 left=[profile[i] for i,x in enumerate(xs) if x<-1.1];right=[profile[i] for i,x in enumerate(xs) if x>1.1];assert all(a>b for a,b in zip(left,left[1:]));assert all(a<b for a,b in zip(right,right[1:]))
 cover=np.array([[[-3.3,3,-1.9],[3.3,3,-1.9],[3.3,3,1.9]],[[-3.3,3,-1.9],[3.3,3,1.9],[-3.3,3,1.9]]]);assert not clear(np.concatenate((alltri,cover)))
 supports=[]
 for name,t in parts.items():
  if not (name.startswith('Guard_post_') or name.startswith('Coping_')):continue
  p=t.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0);x=(lo[0]+hi[0])/2;z=(lo[2]+hi[2])/2
  def gap(tt):
   h=hits(tt,x,z);b=hits(body,x,z);assert h and b;return min(h)-max(b)
  g=gap(t);assert abs(g)<1e-5,(name,g);moved=t.copy();moved[:,:,1]+=.02;assert gap(moved)>.019
  sample_zs=np.linspace(lo[2]+.1,hi[2]-.1,5) if name.startswith('Coping_') else [z]
  for sample_z in sample_zs:
   hh=hits(t,x,sample_z);bb=hits(body,x,sample_z);assert hh and bb and abs(min(hh)-max(bb))<1e-5,(name,'distributed support',sample_z)
  supports.append({'name':name,'gap':g,'footprint_samples':len(sample_zs)})
 assert len(supports)==8
 rail_contacts=[]
 for side in ('Left','Right'):
  rail=parts['Guard_rail_'+side]
  for j in range(3):
   post=parts['Guard_post_'+side+'_'+str(j)];v=post.reshape(-1,3);x=(v[:,0].min()+v[:,0].max())/2;z=(v[:,2].min()+v[:,2].max())/2
   ph=hits(post,x,z);rh=hits(rail,x,z);assert ph and rh and min(rh)<=max(ph)+1e-5
   rail_contacts.append({'rail':'Guard_rail_'+side,'post':j,'overlap':float(max(ph)-min(rh))})
 digest=hashlib.sha256(model.read_bytes()).hexdigest()
 report={'status':'PASS','passed':True,'sha256':digest,'model_sha256':digest,'closed_shells':shells,'ground_bottom_ray_count':len(xs),'profile_heights':profile,'flat_center_height_range':max(center)-min(center),'opposing_monotonic':True,'clearance_region_x':clear_bounds,'coping_excluded_from_free_sky_only':True,'clearance_rays':len(clear_xs)*len(zs),'synthetic_overhead_cap_rejected':True,'support_samples':supports,'rail_post_contacts':rail_contacts,'lifted_support_negative_control_rejected':True,'limitations':['Finite sampled rays, not exhaustive clearance or contact. Intended metal coping footprint is outside the free-sky interior and checked separately for seating.','No self-intersection, sports safety, structural, collision, engine or gameplay verification.']}
 report_path=Path(report_path) if report_path is not None else O/'geometry-check.json'
 report_path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('PASS geometry',len(shells),'shells',len(clear_xs)*len(zs),'clearance rays')
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('model',nargs='?',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args();main(args.model,args.report)
