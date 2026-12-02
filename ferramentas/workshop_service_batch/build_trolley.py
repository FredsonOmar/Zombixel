"""Local original trolley candidate; offline only; no overwrite or integration."""
import argparse, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OWNER='workshop-shed-approved-follow-on-continuous-service'
DEFAULT=ROOT/'output/workshop-service-batch/rebuilds/trolley-candidate/carrinho_ferramentas.glb'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def build(target):
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id')!='workshop_service_batch' or claim.get('owner')!=OWNER: raise RuntimeError('foreign ownership')
    target=target.resolve(); base=(ROOT/'output/workshop-service-batch/rebuilds').resolve()
    if not target.is_relative_to(base) or target.suffix!='.glb': raise ValueError('target outside owned rebuilds')
    meta=target.with_suffix('.asset.json')
    for p in (target,meta):
        if p.exists(): raise FileExistsError(p)
    sys.path.insert(0,str(ROOT/'ferramentas'))
    from build_ak47_classic import GLB,box,tube,unit,cross,sub
    m=GLB(); original=m.mesh
    def mesh(name,faces,material,parent=0):
        tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
        node=original(name,tris,material,parent); prim=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
        uv=[]; tang=[]
        for tri in tris:
            n=unit(cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])))
            axis=max(range(3),key=lambda k:abs(n[k])); ta,bi=(((0,0,1),(0,1,0)) if axis==0 else (((1,0,0),(0,0,1)) if axis==1 else ((1,0,0),(0,1,0))))
            uv.extend(tuple(sum(p[k]*a[k] for k in range(3)) for a in (ta,bi)) for p in tri)
            t=unit(tuple(ta[k]-n[k]*sum(n[j]*ta[j] for j in range(3)) for k in range(3)))
            w=1 if sum(cross(n,t)[k]*bi[k] for k in range(3))>0 else -1
            tang.extend([(*t,w)]*3)
        prim['attributes']['TEXCOORD_0']=m.accessor(uv,'VEC2',2);prim['attributes']['TANGENT']=m.accessor(tang,'VEC4',4)
        return node
    m.mesh=mesh
    paint=m.material('Pintura_azul_grafite',(0.075,0.12,0.15),.58,.64)
    dark=m.material('Borracha_escura',(0.025,0.028,0.03),0,.88)
    steel=m.material('Aco_escovado',(0.30,0.32,0.32),.8,.43)
    black=m.material('Aco_escuro',(0.055,0.06,0.062),.6,.65)
    def b(n,lo,hi,mat,bev=.003): return box(m,n,*[(lo[i]+hi[i])/2 for i in range(3)],*[hi[i]-lo[i] for i in range(3)],mat,bevel=bev)
    b('Corpo',(-.38,.23,-.22),(.38,.90,.22),paint)
    b('Tampo',(-.40,.90,-.24),(.40,.94,.24),steel)
    b('Base',(-.39,.20,-.23),(.39,.23,.23),black)
    for k,(low,high) in enumerate(((.27,.39),(.41,.53),(.55,.67),(.69,.84))):
        b('Gaveta_'+str(k),(-.34,low,.22),(.34,high,.231),paint,.001)
        b('Puxador_'+str(k),(-.24,high-.039,.231),(.24,high-.017,.251),steel,.001)
    for i,x in enumerate((-.30,.30)):
        for j,z in enumerate((-.15,.15)):
            # wheel rolling plane is Y/Z, axle X; radius .085, lowest point exactly ground
            tube(m,f'Roda_{i}_{j}',(x-.035,.085,z),(x+.035,.085,z),.085,dark,sides=24)
            tube(m,f'Eixo_{i}_{j}',(x+.035,.085,z),(x+.043,.085,z),.025,steel,sides=16)
            b(f'Garfo_{i}_{j}',(x-.025,.085,z-.02),(x+.025,.20,z+.02),black,.002)
    target.parent.mkdir(parents=True,exist_ok=True); data=m.save(target)
    info={'id':'workshop_tool_trolley','label':'Carrinho de ferramentas','sha256':hashlib.sha256(data).hexdigest(),'meshes':len(m.doc['meshes']),'triangles':m.triangles,'sources':[],'dependencies':[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':sha(p)} for p in (Path(__file__).resolve(),ROOT/'ferramentas/build_ak47_classic.py')],'status':'candidate_unvalidated','limitations':['artistic dimensions','offline only; no gameplay','geometry contacts, UV tangents, rendering and human aesthetic acceptance not yet validated']}
    meta.write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');print(json.dumps(info,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=DEFAULT);build(p.parse_args().output)
