"""Read-only coplanar-face audit on all transformed container component triangles."""
from pathlib import Path
import argparse, ast, hashlib, importlib.util, itertools, json, types
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def library():
 p=ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py';tree=ast.parse(p.read_text(encoding='utf8'))
 nodes=[n for n in tree.body if not isinstance(n,ast.If) and not (isinstance(n,ast.Import) and any(a.name=='test_geometry' for a in n.names)) and not (isinstance(n,ast.FunctionDef) and n.name=='main')]
 m=types.ModuleType('container_polygon_clip');exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),m.__dict__);return m,p

def collect(path):
 p=ROOT/'ferramentas/forest_lookout_tower/validate.py';s=importlib.util.spec_from_file_location('container_pair_resources',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);a=m.Audit(path.read_bytes());d=a.doc;rows=[]
 def local(n):
  if 'matrix' in n:return np.asarray(n['matrix'],float).reshape(4,4).T
  x,y,z,w=n.get('rotation',[0,0,0,1]);q=np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
  t=np.eye(4);t[:3,:3]=q@np.diag(n.get('scale',[1,1,1]));t[:3,3]=n.get('translation',[0,0,0]);return t
 def visit(i,t):
  n=d['nodes'][i];t=t@local(n)
  if 'mesh' in n:
   faces=[]
   for p in d['meshes'][n['mesh']]['primitives']:
    _,v=a.accessor(p['attributes']['POSITION']);_,ix=a.accessor(p['indices']);v=v@t[:3,:3].T+t[:3,3];faces.extend(v[ix.astype(int).reshape(-1,3)])
   rows.append((n['name'],np.asarray(faces)))
  for child in n.get('children',[]):visit(child,t)
 for i in d['scenes'][d.get('scene',0)]['nodes']:visit(i,np.eye(4))
 return rows

def same_faces(a,b,lib):
 # Work with raw FLOAT-exported planes, using the unchanged 1e-5m tolerance.
 na=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nb=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);na/=np.linalg.norm(na,axis=1)[:,None];nb/=np.linalg.norm(nb,axis=1)[:,None];count=0;area_sum=0.
 for i,ta in enumerate(a):
  for j,tb in enumerate(b):
   if float(na[i]@nb[j])<1-1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>lib.EPS:continue
   drop=int(np.argmax(np.abs(na[i])));axes=[x for x in range(3) if x!=drop];area=lib.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])
   if area>lib.AREA_EPS:count+=1;area_sum+=area
 return count,area_sum

def inspect(path):
 lib,source=library();lib.controls();nodes=collect(path);overlaps=[];pairs=0
 for (name,a),(other,b) in itertools.combinations(nodes,2):
  if np.any(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))<np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))-lib.EPS):continue
  pairs+=1;count,area=same_faces(a,b,lib)
  if count:overlaps.append({'nodes':[name,other],'triangle_pairs':count,'area_m2':area})
 duplicate=same_faces(nodes[0][1],nodes[0][1],lib)[0]>0
 return {'passed':not overlaps and duplicate,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'components':len(nodes),'candidate_pairs':pairs,'same_facing_coplanar_overlaps':overlaps,'duplicate_negative_control_rejected':duplicate,'observer_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'All distinct component triangles; same-facing coplanar positive-area overlap only. Opposed internal contacts accepted. Does not certify absence of noncoplanar interpenetration or self-intersection.','plane_tolerance_m':lib.EPS,'area_tolerance_m2':lib.AREA_EPS}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args();r=inspect(args.model);args.report.write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
