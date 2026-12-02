"""Original independent louver panel; fresh owned staging only, not publisher."""
import argparse, hashlib, importlib.util, json, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OWNER='workshop-shed-continuous-louvered-screen'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def claim():
 d=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
 if d.get('asset_id')!='industrial_louvered_screen' or d.get('owner')!=OWNER: raise ValueError('Foreign claim')
def build(directory):
 claim(); directory=directory.resolve(); allowed=(ROOT/'output/industrial-louvered-screen/rebuilds').resolve()
 if not directory.is_relative_to(allowed) or directory==allowed or directory.exists(): raise ValueError('Unowned or existing target')
 spec=importlib.util.spec_from_file_location('batch_author',ROOT/'ferramentas/workshop_service_batch/build.py'); batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)
 a=batch.Author(); a.m.doc['nodes'][0]['name']='industrial_louvered_screen'
 # Author's projected UVs need triangle-derivative tangents on oblique faces.
 def mesh(name,faces,mat,parent=0):
  tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
  node=a.raw_mesh(name,tris,mat,parent); prim=a.m.doc['meshes'][a.m.doc['nodes'][node]['mesh']]['primitives'][0]; uvs=[]; tangents=[]
  for tri in tris:
   n=a.unit(a.cross(a.sub(tri[1],tri[0]),a.sub(tri[2],tri[0]))); axis=max(range(3),key=lambda k:abs(n[k])); u,v=(((0,0,1),(0,1,0)) if axis==0 else (((1,0,0),(0,0,1)) if axis==1 else ((1,0,0),(0,1,0))))
   uv=[(sum(p[k]*u[k] for k in range(3)),sum(p[k]*v[k] for k in range(3))) for p in tri]; uvs.extend(uv)
   e1=a.sub(tri[1],tri[0]);e2=a.sub(tri[2],tri[0]);d1=a.sub(uv[1],uv[0]);d2=a.sub(uv[2],uv[0]);det=d1[0]*d2[1]-d2[0]*d1[1]
   if abs(det)<1e-12: raise ValueError('Degenerate UV')
   td=tuple((e1[k]*d2[1]-e2[k]*d1[1])/det for k in range(3));bd=tuple((e2[k]*d1[0]-e1[k]*d2[0])/det for k in range(3));t=a.unit(tuple(td[k]-n[k]*sum(td[j]*n[j] for j in range(3)) for k in range(3))); w=1 if sum(a.cross(n,t)[k]*bd[k] for k in range(3))>0 else -1;tangents.extend([(*t,w)]*3)
  prim['attributes']['TEXCOORD_0']=a.m.accessor(uvs,'VEC2',2);prim['attributes']['TANGENT']=a.m.accessor(tangents,'VEC4',4)
  return node
 a.mesh=mesh
 def box(name,lo,hi,mat): a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],mat)
 for label,x in [('left',-.9),('right',.9)]:
  box('foot_'+label,(x-.13,0,-.28),(x+.13,.06,.28),a.dark)
  box('post_'+label,(x-.06,.06,-.09),(x+.06,1.86,.09),a.paint)
 for label,y in [('bottom',.13),('top',1.76)]: box('rail_'+label,(-.84,y,-.075),(.84,y+.10,.075),a.paint)
 # Independent angled rectangular slats, 28 degrees to horizontal in the YZ plane.
 angle=math.radians(28);dy=math.sin(angle)*.15;dz=math.cos(angle)*.15;th=.018; ny=math.cos(angle)*th/2;nz=-math.sin(angle)*th/2
 for i in range(7):
  y=.37+i*.205
  poly=[(y-dy/2-ny,-dz/2-nz),(y+dy/2-ny,dz/2-nz),(y+dy/2+ny,dz/2+nz),(y-dy/2+ny,-dz/2+nz)]
  a.prism_x(f'louver_{i:02}',-.84,.84,poly,a.steel)
 claim();directory.mkdir(parents=True,exist_ok=False);path=directory/'painel_venezianas.glb';raw=a.m.save(path)
 deps=[Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
 meta={'schema':1,'id':'industrial_louvered_screen','owner':OWNER,'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Analytic scalar PBR without maps','Artistic dimensions; no structural or ventilation certification','No gameplay integration or human aesthetic approval']}
 (directory/'painel_venezianas.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8');print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);build(p.parse_args().directory)
