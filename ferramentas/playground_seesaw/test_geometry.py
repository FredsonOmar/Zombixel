"""Finite transformed-triangle assembly checks; not a safety certification."""
from pathlib import Path
import argparse,importlib.util,json,hashlib,sys
import numpy as np
R=Path(__file__).resolve().parents[2]
def module(path):
 s=importlib.util.spec_from_file_location('observer_'+path.stem,str(path));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=hashlib.sha256(a.model.read_bytes()).hexdigest()
 try:
  aud=module(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);report=aud.run();assert not report['errors'] and not report['warnings'];helper=module(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(aud);ray=helper.ray_hits
  expected={'beam','cosmetic axle'}
  for side in ['left','right']:
   expected.update(side+' '+x for x in ['pad','footplate','cheek','seat','grip leg front','grip leg back','grip crossbar','buffer foot','buffer'])
  assert set(parts)==expected,(set(parts),expected)
  # Closure and signed volume on transformed geometry, welding export split vertices only for testing.
  shell={}
  for name,tri in parts.items():
   edges={};orientation={};vol=0
   for t in tri:
    vol+=float(np.dot(t[0],np.cross(t[1],t[2])))/6
    v=[tuple(np.round(x,7)) for x in t]
    for i in range(3):
     a1,b1=v[i],v[(i+1)%3];e=tuple(sorted((a1,b1)));edges[e]=edges.get(e,0)+1;orientation[e]=orientation.get(e,0)+(1 if a1<b1 else -1)
   assert vol>1e-8 and all(x==2 for x in edges.values()) and all(x==0 for x in orientation.values()),(name,vol)
   shell[name]={'volume':vol,'edges':len(edges)}
  down=np.array([0.,-1.,0.]);contacts=[]
  def gap(upper,lower,x,z):
   origin=np.array([x,2.,z]);up=ray(upper,origin,down);lo=ray(lower,origin,down)
   if not up or not lo:return None
   return abs(max(up)-min(lo))
  def contact(u,l,x,z):
   g=gap(parts[u],parts[l],x,z);assert g is not None and g<1e-5,(u,l,g);contacts.append([u,l,x,z,g])
   assert gap(parts[u]+np.array([0.,.03,0.]),parts[l],x,z)>.02
   assert gap(parts[u],np.empty((0,3,3)),x,z) is None
  for side,sign in [('left',-1),('right',1)]:
   z=-sign*.25
   assert abs(parts[side+' pad'][:,:,1].min())<1e-6
   assert abs(parts[side+' buffer foot'][:,:,1].min())<1e-6
   contact(side+' footplate',side+' pad',0,z)
   contact(side+' cheek',side+' footplate',0,z)
   contact(side+' buffer',side+' buffer foot',sign*1.56,0)
   contact(side+' seat','beam',sign*1.42,0)
   for leg,y in [('front',-.089),('back',.089)]:
    contact(side+' grip leg '+leg,'beam',sign*1.04,-y)
    contact(side+' grip crossbar',side+' grip leg '+leg,sign*1.04,-y)
   assert parts[side+' buffer'][:,:,1].max()<parts['beam'][:,:,1].min()-.1
  # Cosmetic axle intersects each cheek and beam, using actual triangle intervals on transverse axis.
  axle=parts['cosmetic axle'];direction=np.array([0.,0.,1.]);origin=np.array([0.,.77,-1.]);ah=ray(axle,origin,direction);assert ah
  for name in ['beam','left cheek','right cheek']:
   bh=ray(parts[name],origin,direction);assert bh and min(max(ah),max(bh))>max(min(ah),min(bh)),name
   shifted=ray(axle+np.array([0.,.5,0.]),origin,direction);assert not shifted
   assert not ray(np.empty((0,3,3)),origin,direction)
  # Four-sided boxes only: verify faces align with world axes before exact AABB overlap tests.
  for name,tri in parts.items():
   if name=='cosmetic axle':continue
   normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
   assert np.all(np.max(np.abs(normals),axis=1)>.99999),name
   corners=np.unique(np.round(tri.reshape(-1,3),6),axis=0)
   assert len(corners)==8 and all(len(np.unique(corners[:,axis]))==2 for axis in range(3)),name
  names=[n for n in parts if n!='cosmetic axle']; overlaps=[]
  def overlap(v,w):
   v=v.reshape(-1,3);w=w.reshape(-1,3);return np.minimum(v.max(axis=0),w.max(axis=0))-np.maximum(v.min(axis=0),w.min(axis=0))
  for i,n in enumerate(names):
   for m in names[i+1:]:
    depth=overlap(parts[n],parts[m])
    if np.all(depth>1e-5):overlaps.append([n,m,depth.tolist()])
  assert not overlaps,overlaps
  assert np.all(overlap(parts['beam'],parts['beam']+np.array([0.,.01,0.]))>1e-5)
  alltri=np.concatenate(list(parts.values())); voids=[]
  for x in [-1.04,1.04]:
   # ray through actual open U, transverse to profile
   origin=np.array([x-.20,1.04,0.]);d=np.array([1.,0.,0.]);hits=[t for t in ray(alltri,origin,d) if t<.40];assert not hits,(x,hits)
   blocker=parts['left grip leg front'].copy();blocker[:,:,0]+=x+1.04;blocker[:,:,2]-=.115
   assert any(t<.40 for t in ray(np.concatenate([alltri,blocker]),origin,d));voids.append(x)
  origin=np.array([.60,.40,-1.]);d=np.array([0.,0.,1.]);assert not [t for t in ray(alltri,origin,d) if t<2.]
  blocker=parts['left cheek'].copy();blocker[:,:,0]+=.60;blocker[:,:,2]+=.25
  assert any(t<2 for t in ray(np.concatenate([alltri,blocker]),origin,d))
  out={'passed':True,'sha256':digest,'status':'PASS','shells':shell,'contacts':contacts,'axle_intended_laps':['beam','left cheek','right cheek'],'open_grip_all_assembly_rays':voids,'underbeam_all_assembly_window':True,'synthetic_blockers_rejected':True,'lifted_and_removed_each_support_controls':True,'limitations':'Finite samples only; axle cylinder intersection checked by actual triangle rays, not AABB. Not safety, collision or structural certification.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n');print('PASS',digest)
if __name__=='__main__':main()
