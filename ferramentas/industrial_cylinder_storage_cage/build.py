"""Original static cage; outputs exclusively to this asset's rebuilds namespace."""
import argparse, hashlib, importlib.util, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('batch_builder',ROOT/'ferramentas/workshop_service_batch/build.py'); batch=importlib.util.module_from_spec(spec); spec.loader.exec_module(batch)
OWNER='workshop-shed-continuous-cylinder-cage'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(path):
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if claim['asset_id']!='industrial_cylinder_storage_cage' or claim['owner']!=OWNER: raise ValueError('owner mismatch')
    path=path.resolve(); allowed=(ROOT/'output/industrial-cylinder-storage-cage/rebuilds').resolve()
    if not path.is_relative_to(allowed) or path.suffix!='.glb': raise ValueError('unowned output')
    if path.exists() or path.with_suffix('.asset.json').exists(): raise FileExistsError(path)
    a=batch.Author(); a.m.doc['nodes'][0]['name']='industrial_cylinder_storage_cage'
    # Correct the reusable author's projection for every oblique triangle.
    raw=a.raw_mesh
    def mesh(name,faces,mat,parent=0):
        tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]; node=raw(name,tris,mat,parent)
        prim=a.m.doc['meshes'][a.m.doc['nodes'][node]['mesh']]['primitives'][0]; uvs=[]; tans=[]
        for tri in tris:
            n=a.unit(a.cross(a.sub(tri[1],tri[0]),a.sub(tri[2],tri[0]))); axis=max(range(3),key=lambda k:abs(n[k])); u,v=(((0,0,1),(0,1,0)) if axis==0 else (((1,0,0),(0,0,1)) if axis==1 else ((1,0,0),(0,1,0))))
            uv=[(sum(p[k]*u[k] for k in range(3)),sum(p[k]*v[k] for k in range(3))) for p in tri]; uvs.extend(uv)
            e1=a.sub(tri[1],tri[0]); e2=a.sub(tri[2],tri[0]); d1=a.sub(uv[1],uv[0]); d2=a.sub(uv[2],uv[0]); det=d1[0]*d2[1]-d2[0]*d1[1]
            td=tuple((e1[k]*d2[1]-e2[k]*d1[1])/det for k in range(3)); bd=tuple((e2[k]*d1[0]-e1[k]*d2[0])/det for k in range(3)); tang=a.unit(tuple(td[k]-n[k]*sum(td[j]*n[j] for j in range(3)) for k in range(3))); w=1 if sum(a.cross(n,tang)[k]*bd[k] for k in range(3))>0 else -1; tans.extend([(*tang,w)]*3)
        prim['attributes']['TEXCOORD_0']=a.m.accessor(uvs,'VEC2',2); prim['attributes']['TANGENT']=a.m.accessor(tans,'VEC4',4); return node
    a.m.mesh=mesh; a.mesh=mesh
    def box(name,lo,hi,mat,bevel=0):
        a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],mat)
    a.b=box
    a.b('Plinto',(-1.6,0,-1.05),(1.6,.16,1.05),a.light,0)
    # +Z is front; roof underside is y=2.55+0.15*z.
    for i,x in enumerate((-1.42,1.42)):
      for j,z in enumerate((-0.88,0.88)):
        name=f'Pilar_{i}_{j}'; a.prism_x(name,x-.05,x+.05,[(.16,z-.05),(.16,z+.05),(2.55+.15*(z+.05),z+.05),(2.55+.15*(z-.05),z-.05)],a.dark); a.contact(name,'Plinto')
    a.prism_x('Telhado',-1.65,1.65,[(2.55+.15*(-1.15),-1.15),(2.55+.15*1.15,1.15),(2.67+.15*1.15,1.15),(2.67+.15*(-1.15),-1.15)],a.steel)
    # Rails end on pillars, bars end on horizontal rails, no crossing solids.
    for side,x in enumerate((-1.42,1.42)):
      for level,y in enumerate((.26,2.22)):
        a.b(f'Lateral_trilho_{side}_{level}',(x-.035,y,-.83),(x+.035,y+.06,.83),a.paint,0)
      for k in range(9):
        z=-.72+k*.18; a.b(f'Lateral_grade_{side}_{k}',(x-.018,.32,z-.018),(x+.018,2.22,z+.018),a.steel,0)
    for panel,z in [('Fundo',-.88),('Portao',.88)]:
      for level,y in enumerate((.26,2.22)):
        a.b(f'{panel}_trilho_{level}',(-1.37,y,z-.035),(1.37,y+.06,z+.035),a.paint,0)
      for k in range(15):
        x=-1.26+k*.18; a.b(f'{panel}_grade_{k}',(x-.018,.32,z-.018),(x+.018,2.22,z+.018),a.steel,0)
    # Gate stiles terminate against both existing rails; latch sits on the
    # outward face of the central grille bar without intersecting it.
    for name,x0,x1 in [('Portao_montante_esquerdo',-1.37,-1.30),('Portao_montante_direito',1.30,1.37)]:
        a.b(name,(x0,.32,.845),(x1,2.22,.915),a.dark,0)
    a.b('Portao_trinco',(-.045,1.12,.898),(.09,1.20,.95),a.dark,0)
    path.parent.mkdir(parents=True,exist_ok=True); rawbytes=a.m.save(path)
    deps=[Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
    meta={'schema':1,'id':'industrial_cylinder_storage_cage','owner':OWNER,'sha256':hashlib.sha256(rawbytes).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'contacts':a.contacts,'special':[],'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Artistic static representation, not engineering or safety certification','No cylinders, signage, equipment, animation or collision']}
    path.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8'); print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);build(p.parse_args().path)
