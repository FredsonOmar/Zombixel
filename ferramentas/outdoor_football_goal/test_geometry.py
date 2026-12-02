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
 graph=[]
 for side in ('left','right'):
  graph.extend([('post '+side,'runner '+side,1,-1,'u'),('crossbar','post '+side,1,-1,'l'),('brace '+side,'runner '+side,1,-1,'u'),('brace '+side,'post '+side,2,1,'u')])
 graph += [('rear crossmember','runner left',0,-1,'u'),('rear crossmember','runner right',0,1,'u')]
 assert set(parts)=={n for x in graph for n in x[:2]}
 volumes={}; boxes={}
 for name,t in parts.items():
  edges={};orient={};v=0
  for tri in t:
   v+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;vs=[tuple(np.round(x,6)) for x in tri]
   for a,b in zip(vs,vs[1:]+vs[:1]):
    e=tuple(sorted((a,b)));edges[e]=edges.get(e,0)+1;orient[e]=orient.get(e,0)+(1 if a<b else -1)
  assert v>1e-9 and all(x==2 for x in edges.values()) and all(x==0 for x in orient.values()),name
  volumes[name]=v
  if not name.startswith('brace'):
   pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);levels=[np.unique(pts[:,i]) for i in range(3)]
   assert len(pts)==8 and all(len(l)==2 for l in levels) and set(map(tuple,pts))==set(itertools.product(*levels)),name
   boxes[name]=bounds(t)
 # Convex SAT: face normals and cross-products of every edge pair.
 def overlap(a,b):
  va=np.unique(np.round(a.reshape(-1,3),7),axis=0);vb=np.unique(np.round(b.reshape(-1,3),7),axis=0)
  ea=np.concatenate((a[:,1]-a[:,0],a[:,2]-a[:,1],a[:,0]-a[:,2]));eb=np.concatenate((b[:,1]-b[:,0],b[:,2]-b[:,1],b[:,0]-b[:,2]))
  axes=list(C.normal(a))+list(C.normal(b))+[np.cross(x,y) for x in ea for y in eb]
  for axis in axes:
   length=np.linalg.norm(axis)
   if length<1e-8:continue
   axis=axis/length;pa=va@axis;pb=vb@axis
   if min(max(pa),max(pb))-max(min(pa),min(pb))<=TOL:return False
  return True
 # Both braces are convex: every triangle plane bounds all vertices.
 for name,t in parts.items():
  pts=t.reshape(-1,3)
  for tri,n in zip(t,C.normal(t)):
   assert np.max((pts-tri[0])@n)<TOL,name
 names=sorted(parts);assert not [(a,b) for i,a in enumerate(names) for b in names[i+1:] if overlap(parts[a],parts[b])];assert overlap(parts[names[0]],parts[names[0]])
 assert not [(a,b,v) for i,a in enumerate(names) for b in names[i+1:] for v in C.same_facing_overlap(parts[a],parts[b]) if v['projected_area_m2']>4*TOL*.08]
 assert C.same_facing_overlap(parts['brace left'],parts['brace left']) and C.same_facing_overlap(parts['post left'],parts['post left'])
 contacts=[]
 for u,l,axis,direction,foot in graph:
  result=coverage(parts,u,l,axis,direction,foot);assert result,(u,l,'coverage')
  for offset in (.03,-.03):
   moved=dict(parts);v=np.zeros(3);v[axis]=offset;moved[u]=parts[u]+v;assert coverage(moved,u,l,axis,direction,foot) is None,(u,l,offset)
  removed=dict(parts);del removed[l];assert coverage(removed,u,l,axis,direction,foot) is None
  tangent=(axis+1)%3;moved=dict(parts);v=np.zeros(3);v[tangent]=10;moved[u]=parts[u]+v;assert coverage(moved,u,l,axis,direction,foot) is None
  contacts.append(result)
 def grounded(p):return all(abs(bounds(p['runner '+s])[0][1])<TOL for s in ('left','right'))
 assert grounded(parts) and not grounded({n:t+np.array([0,.03,0]) for n,t in parts.items()})
 H=load(R/DEPENDENCIES[2]);ray=H.ray_hits;alltri=np.concatenate(list(parts.values()))
 def blocked(t,o,d,L):return any(1e-6<x<L-1e-6 for x in ray(t,np.array(o,float),np.array(d,float)))
 samples=[]
 for x in np.linspace(-1.3,1.3,9):
  for y in np.linspace(.18,1.8,6):
   o=[float(x),float(y),.15];assert not blocked(alltri,o,[0,0,-1],.3)
   fake=parts['runner left'].copy();fake=(fake-fake.reshape(-1,3).mean(0))*.25+np.array([x,y,0]);assert blocked(np.concatenate([alltri,fake]),o,[0,0,-1],.3);samples.append(o)
 assert blocked(alltri,[-1.46,1,.15],[0,0,-1],.3)
 assert blocked(alltri,[0,1.96,.15],[0,0,-1],.3)
 return {'inventory':names,'support_interfaces':contacts,'per_interface_removed_gap_buried_separated_controls':True,'volumes':volumes,'convex_sat_pairs':28,'duplicate_solid_control':True,'ground_and_whole_lift_control':True,'opening_sample_count':len(samples),'synthetic_obstruction_controls':True,'limitations':'Finite opening samples, convex SAT external pairs, no structural, physical or gameplay certification; side frame remains open between braces.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=sha(a.model)
 try:
  audit=load(R/DEPENDENCIES[0]).RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  parts=load(R/DEPENDENCIES[2]).transformed_parts(audit);result=verify(parts);result['world_normal_winding_corner_samples']=world_normals(audit,parts)
  result.update(passed=True,sha256=digest,verification_script_sha256=sha(Path(__file__)),dependency_hashes={n:sha(R/n) for n in DEPENDENCIES})
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2),encoding='utf8');raise
 a.report.write_text(json.dumps(result,indent=2),encoding='utf8');print('PASS',digest)
if __name__=='__main__':main()
