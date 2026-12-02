"""Original local platform builder; fresh owned staging destinations only."""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('batch_builder',ROOT/'ferramentas/workshop_service_batch/build.py'); batch=importlib.util.module_from_spec(spec); spec.loader.exec_module(batch)
OWNER='workshop-shed-continuous-maintenance-platform'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(path):
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if claim['asset_id']!='industrial_maintenance_platform' or claim['owner']!=OWNER: raise ValueError('owner mismatch')
    path=path.resolve(); allowed=(ROOT/'output/industrial-maintenance-platform/rebuilds').resolve()
    if not path.is_relative_to(allowed) or path.suffix!='.glb': raise ValueError('unowned output')
    if path.exists() or path.with_suffix('.asset.json').exists(): raise FileExistsError(path)
    a=batch.Author(); a.m.doc['nodes'][0]['name']='industrial_maintenance_platform'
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
    def box(name,lo,hi,mat):
        a.prism_x(name,lo[0],hi[0],[(lo[1],lo[2]),(hi[1],lo[2]),(hi[1],hi[2]),(lo[1],hi[2])],mat)
    # X is stair travel, Y is height, Z is width. Nominal five rises of .18 m.
    for i in range(4):
        x=-1.2+i*.30; h=(i+1)*.18
        box(f'Degrau_{i+1}',(x,h-.06,-.45),(x+.30,h,.45),a.steel)
        for j,z in enumerate((-.37,.37)):
            box(f'Apoio_degrau_{i+1}_{j}',(x+.03,0,z-.04),(x+.11,h-.06,z+.04),a.dark)
            a.contact(f'Apoio_degrau_{i+1}_{j}',f'Degrau_{i+1}')
    box('Patamar',(0,.84,-.70),(1.30,.90,.70),a.steel)
    for i,x in enumerate((.10,1.12)):
        for j,z in enumerate((-.59,.59)):
            box(f'Pe_{i}_{j}',(x,0,z-.04),(x+.08,.84,z+.04),a.dark);a.contact(f'Pe_{i}_{j}','Patamar')
    def prism_z(name, poly, zl, zh, mat):
        # Convex CCW polygon in XY, extruded along Z.
        low=[(x,y,zl) for x,y in poly]; high=[(x,y,zh) for x,y in poly]
        faces=[list(reversed(low)), high]
        for i in range(len(poly)):
            j=(i+1)%len(poly); faces.append([low[i],low[j],high[j],high[i]])
        a.pieces[name]={'shape':'prism_z','profile':poly,'z':[zl,zh]}
        a.mesh(name,faces,mat)
    rail_y=lambda x: 1.08+.6*(x+1.15)
    for side,z in enumerate((-.41,.41)):
        for i,x in enumerate((.10,1.12)):
            box(f'Poste_patamar_{side}_{i}',(x,.90,z-.04),(x+.08,1.91,z+.04),a.paint);a.contact(f'Poste_patamar_{side}_{i}','Patamar')
        box(f'Guarda_lateral_{side}',(.18,1.83,z-.04),(1.12,1.91,z+.04),a.paint)
        for i in (0,3):
            x=-1.2+i*.30; h=(i+1)*.18; l=x+.05; r=x+.13
            prism_z(f'Poste_escada_{side}_{i}',[(l,h),(r,h),(r,rail_y(r)),(l,rail_y(l))],z-.04,z+.04,a.paint)
        l,r=-1.15,.10
        prism_z(f'Corrimao_{side}',[(l,rail_y(l)),(r,rail_y(r)),(r,rail_y(r)+.08),(l,rail_y(l)+.08)],z-.04,z+.04,a.paint)
    box('Guarda_fundo', (1.12,1.83,-.37),(1.20,1.91,.37),a.paint)
    path.parent.mkdir(parents=True,exist_ok=True); rawbytes=a.m.save(path)
    deps=[Path(__file__).resolve(),HERE/'ownership.json',ROOT/'ferramentas/workshop_service_batch/build.py',ROOT/'ferramentas/build_ak47_classic.py']
    meta={'schema':1,'id':'industrial_maintenance_platform','owner':OWNER,'sha256':hashlib.sha256(rawbytes).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'contacts':a.contacts,'special':[],'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps},'limitations':['Human appearance, Godot, collision and integration pending','Artistic static representation, not engineering certification']}
    path.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8'); print(json.dumps({'path':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);build(p.parse_args().path)
