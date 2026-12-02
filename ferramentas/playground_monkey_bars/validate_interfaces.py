"""Current export: planar triangle coverage, complete support mutations and normals.
Extends original QA without changing candidate/modeling recipe or its renders.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,itertools
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5
DEPENDENCIES=['ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(path):
 s=importlib.util.spec_from_file_location('ladder_supp_'+path.stem,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load(R/DEPENDENCIES[3])
def bounds(tri):
 v=tri.reshape(-1,3);return v.min(0),v.max(0)

def coverage(parts,u,l,axis,direction,footprint):
 if u not in parts or l not in parts:return None
 U,L=parts[u],parts[l];ub,lb=bounds(U),bounds(L)
 height=ub[1 if direction>0 else 0][axis];other=lb[0 if direction>0 else 1][axis]
 if abs(height-other)>TOL:return None
 def faces(t,plane,sign):
  return t[(np.max(np.abs(t[:,:,axis]-plane),axis=1)<=TOL)&(C.normal(t)[:,axis]*sign>.99999)]
 U=faces(U,height,direction);L=faces(L,other,-direction)
 if not len(U) or not len(L):return None
 region=U if footprint=='u' else L
 expected=sum(C.area3(t) for t in region);axes=[k for k in range(3) if k!=axis]
 covered=sum(C.projected_overlap(t[:,axes],s[:,axes]) for t in U for s in L)
 edges={}
 for tri in region:
  for a,b in zip(tri,np.roll(tri,-1,axis=0)):
   key=tuple(sorted([tuple(np.round(a,7)),tuple(np.round(b,7))]));edges.setdefault(key,[]).append(float(np.linalg.norm(a-b)))
 perimeter=sum(v[0] for v in edges.values() if len(v)==1);area_tol=perimeter*TOL
 if abs(expected-covered)>max(area_tol,1e-10):return None
 return {'piece':u,'support':l,'axis':axis,'outward_direction':direction,'required_footprint':u if footprint=='u' else l,'area_m2':expected,'covered_area_m2':covered,'area_residual_m2':expected-covered,'edge_based_area_tolerance_m2':area_tol,'gap_m':height-other}

def world_normals(audit,parts):
 doc=audit.doc;count=0
 def walk(index,parent):
  nonlocal count
  n=doc['nodes'][index]
  if 'matrix' in n:local=np.asarray(n['matrix'],float).reshape(4,4,order='F')
  else:
   x,y,z,w=n.get('rotation',[0,0,0,1]);local=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]],float);local=local@np.diag([*n.get('scale',[1,1,1]),1]);local[:3,3]=n.get('translation',[0,0,0])
  world=parent@local
  if 'mesh' in n:
   normals=[];triangles=[]
   for p in doc['meshes'][n['mesh']]['primitives']:
    pos=np.asarray(audit.accessor(p['attributes']['POSITION'])[1],float);nor=np.asarray(audit.accessor(p['attributes']['NORMAL'])[1],float);ids=np.asarray(audit.accessor(p['indices'])[1],int).reshape(-1,3)
    verts=(np.c_[pos,np.ones(len(pos))]@world.T)[:,:3];nor=nor@np.linalg.inv(world[:3,:3]);nor/=np.linalg.norm(nor,axis=1)[:,None]
    triangles.extend(verts[ids]);normals.extend(nor[ids])
   triangles=np.asarray(triangles);normals=np.asarray(normals);face=C.normal(triangles)
   assert np.all(np.einsum('ij,ikj->ik',face,normals)>.99999),n['name']
   assert np.allclose(triangles,parts[n['name']],atol=1e-12,rtol=0)
   count+=int(normals.shape[0]*3)
  for child in n.get('children',[]):walk(child,world)
 for index in doc['scenes'][doc.get('scene',0)]['nodes']:walk(index,np.eye(4))
 return count

def verify(parts):
 corners=[x+' '+y for x in ('west','east') for y in ('south','north')]
 graph=[]
 for c in corners:graph.extend([('plate '+c,'pad '+c,1,-1,'u'),('post '+c,'plate '+c,1,-1,'u'),('rail '+c.split()[1],'post '+c,1,-1,'l')])
 for i in range(8):graph.extend([(f'top rung {i:02}','rail south',2,1,'u'),(f'top rung {i:02}','rail north',2,-1,'u')])
 for i in range(4):graph.extend([(f'access rung {i:02}','post west south',2,1,'u'),(f'access rung {i:02}','post west north',2,-1,'u')])
 required={n for entry in graph for n in entry[:2]};assert set(parts)==required
 # Complete-box proof remains independent of original ray/bounds observer.
 for name,t in parts.items():
  pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);levels=[np.unique(pts[:,k]) for k in range(3)]
  assert all(len(a)==2 for a in levels) and len(pts)==8 and set(map(tuple,pts))==set(itertools.product(*levels)),name
 contacts=[];controls=[]
 for u,l,axis,direction,footprint in graph:
  result=coverage(parts,u,l,axis,direction,footprint);assert result,(u,l,'coverage')
  # Move perpendicular to interface; both gap and penetration must fail.
  for offset in (.03,-.03):
   moved=dict(parts);v=np.zeros(3);v[axis]=offset;moved[u]=parts[u]+v
   assert coverage(moved,u,l,axis,direction,footprint) is None,(u,l,'offset',offset)
  removed=dict(parts);del removed[l];assert coverage(removed,u,l,axis,direction,footprint) is None,(u,l,'removed')
  # Beyond entire overlap region on a tangent, not a falsely detached small shift.
  tangent=next(k for k in range(3) if k!=axis);v=np.zeros(3);v[tangent]=10.;detached=dict(parts);detached[u]=parts[u]+v
  assert coverage(detached,u,l,axis,direction,footprint) is None,(u,l,'true separation')
  contacts.append(result);controls.append({'piece':u,'support':l,'missing_support':True,'normal_gap_003m':True,'normal_penetration_003m':True,'tangent_separation_10m':True})
 def ground(p):return all(abs(bounds(p['pad '+c])[0][1])<=TOL for c in corners)
 assert ground(parts);raised={n:t+np.array([0.,.03,0.]) for n,t in parts.items()};assert not ground(raised)
 return {'support_interfaces':contacts,'per_interface_negative_controls':controls,'all_four_grounded':True,'whole_assembly_lifted_rejected':True,'tolerance_m':TOL,'limitations':['Planar clipped triangle support covers declared part/support face only, not engineering or safe load.','Rail spans deliberately extend between separated post supports; a post footprint is the required rail-end interface.','Finite original passage rays do not prove full human swept or motion clearance.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=sha(a.model)
 try:
  audit=load(R/DEPENDENCIES[0]).RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  H=load(R/DEPENDENCIES[2]);parts=H.transformed_parts(audit);result=verify(parts);result['world_normal_winding_corner_samples']=world_normals(audit,parts)
  result.update(passed=True,sha256=digest,verification_script_sha256=sha(Path(__file__)),dependency_hashes={n:sha(R/n) for n in DEPENDENCIES})
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n',encoding='utf8');raise
 a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('PASS',len(result['support_interfaces']),'clipped interfaces and all support controls;',result['world_normal_winding_corner_samples'],'world normal/winding corners',digest)
if __name__=='__main__':main()
