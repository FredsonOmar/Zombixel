"""Original static workshop cutaway, locally script-authored in Y-up art metres.
No engine/gameplay changes. Uses read-only GLB primitives; Mixar reimports for render.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
MODEL=ROOT/'assets/environment_3d/workshop_interior/interior_oficina.glb'
OUTPUT=ROOT/'output/workshop-interior'
OWNER='workshop-shed-approved-follow-on-interior'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def preflight(target):
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    if claim['asset_id']!='workshop_interior' or claim['owner']!=OWNER:
        raise RuntimeError('Foreign ownership')
    for record in claim['protected']:
        if sha(ROOT/record['path'])!=record['sha256']:
            raise RuntimeError('Approved exterior source changed: '+record['path'])
    target=target.resolve()
    allowed=(ROOT/'assets/environment_3d/workshop_interior').resolve() if target==MODEL.resolve() else (OUTPUT/'rebuilds').resolve()
    if not target.is_relative_to(allowed) or target.suffix!='.glb':
        raise ValueError('Model/sidecar must remain inside the owned model or rebuild directory')
    for p in (target,target.with_suffix('.asset.json')):
        if p.exists(): raise FileExistsError('Refuse overwrite: '+str(p))
    return claim,target


def build(target):
    claim,target=preflight(target)
    sys.path.insert(0,str(ROOT/'ferramentas'))
    from build_ak47_classic import GLB,box,tube,unit,cross,sub
    sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
    from materials import add_surface,rgb,tinted_scan
    m=GLB();m.doc['nodes'][0]['name']='Workshop_interior_cutaway'
    original=m.mesh
    specs={};contacts=[]
    def mesh(name,faces,material,parent=0):
        # Triangulate first, then derive each tangent from the actual UV projection.
        tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
        node=original(name,tris,material,parent)
        prim=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
        uvs=[];tans=[]
        tile=2.0 if material in (floor,brick) else 1.0
        for tri in tris:
            n=unit(cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])))
            axis=max(range(3),key=lambda k:abs(n[k]))
            ta,bi=(((0,0,1),(0,1,0)) if axis==0 else (((1,0,0),(0,0,1)) if axis==1 else ((1,0,0),(0,1,0))))
            uv=[(sum(p[k]*ta[k] for k in range(3))/tile,sum(p[k]*bi[k] for k in range(3))/tile) for p in tri]
            t=unit(tuple(ta[k]-n[k]*sum(n[j]*ta[j] for j in range(3)) for k in range(3)))
            w=1 if sum(cross(n,t)[k]*bi[k] for k in range(3))>0 else -1
            uvs.extend(uv);tans.extend([(*t,w)]*3)
        prim['attributes']['TEXCOORD_0']=m.accessor(uvs,'VEC2',2)
        prim['attributes']['TANGENT']=m.accessor(tans,'VEC4',4)
        return node
    m.mesh=mesh
    floor=add_surface(m,'concreto_piso','concrete_floor_worn_001',normal_strength=.40,roughness=.97,roughness_floor=.76)
    brick=add_surface(m,'alvenaria_interior','brick_wall_006',normal_strength=.45,roughness=.98,roughness_floor=.78)
    paint=m.material('aco_pintado_verde_cinza',rgb('4d625a'),.25,.72)
    steel=m.material('aco_acetinado',rgb('8a8e88'),.72,.43)
    dark=m.material('metal_escuro',rgb('303733'),.45,.64)
    binmat=m.material('recipiente_cinza',rgb('676c65'),.25,.80)
    scrap=m.material('sucata_metalica',rgb('716a5c'),.62,.70)
    def b(name,lo,hi,mat,bevel=.002):
        if name in specs:raise ValueError('Duplicate piece '+name)
        lo,hi=tuple(lo),tuple(hi)
        size=[hi[k]-lo[k] for k in range(3)]
        if min(size)<=0:raise ValueError('Nonpositive piece '+name)
        specs[name]={'min':lo,'max':hi,'shape':'beveled_box','bevel':min(bevel,min(size)*.20)}
        return box(m,name,*[(lo[k]+hi[k])/2 for k in range(3)],*size,mat,bevel=specs[name]['bevel'])
    def contact(child,support,axis=1,kind='above'):
        contacts.append({'child':child,'support':support,'axis':axis,'kind':kind})
    def on_floor(name,lo,hi,mat,bevel=.002):
        b(name,lo,hi,mat,bevel);contact(name,'Piso')
    b('Piso',(-4,0,-3),(4,.16,3),floor)
    on_floor('Parede_fundo',(-4,.16,-3),(4,3.16,-2.80),brick)
    on_floor('Parede_esquerda',(-4,.16,-2.80),(-3.80,3.16,3),brick)
    # Bench: four legs reach the worktop directly; horizontal rails butt to legs.
    xs=(-3.00,-.06);zs=(-2.38,-1.74)
    for i,x in enumerate(xs):
        for j,z in enumerate(zs):on_floor(f'Bancada_perna_{i}_{j}',(x-.04,.16,z-.04),(x+.04,.94,z+.04),paint)
    for j,z in enumerate(zs):
        name=f'Bancada_travessa_{j}'
        b(name,(-2.96,.36,z-.03),(-.10,.43,z+.03),paint)
        contact(name,f'Bancada_perna_0_{j}',0);contact(f'Bancada_perna_1_{j}',name,0)
    b('Bancada_tampo',(-3.25,.94,-2.55),(.20,1.02,-1.56),steel,.004)
    for i in range(2):
        for j in range(2):contact('Bancada_tampo',f'Bancada_perna_{i}_{j}')
    # Vise cosmetic exterior, static jaws with an obvious open gap above the body.
    b('Bancada_morsa_base',(-.92,1.02,-2.25),(-.42,1.08,-1.72),dark,.003);contact('Bancada_morsa_base','Bancada_tampo')
    b('Bancada_morsa_corpo',(-.82,1.08,-2.21),(-.52,1.30,-1.77),paint,.004);contact('Bancada_morsa_corpo','Bancada_morsa_base')
    b('Bancada_morsa_fixa',(-.87,1.30,-2.21),(-.47,1.42,-2.12),dark);contact('Bancada_morsa_fixa','Bancada_morsa_corpo')
    b('Bancada_morsa_movel',(-.87,1.30,-1.86),(-.47,1.42,-1.77),dark);contact('Bancada_morsa_movel','Bancada_morsa_corpo')
    b('Bancada_morsa_mordente_fixo',(-.87,1.32,-2.12),(-.47,1.40,-2.102),steel,.001);contact('Bancada_morsa_mordente_fixo','Bancada_morsa_fixa',2)
    b('Bancada_morsa_mordente_movel',(-.87,1.32,-1.878),(-.47,1.40,-1.86),steel,.001);contact('Bancada_morsa_movel','Bancada_morsa_mordente_movel',2)
    b('Bancada_morsa_fuso',(-.695,1.175,-1.77),(-.645,1.225,-1.47),steel,.003);contact('Bancada_morsa_fuso','Bancada_morsa_corpo',2)
    b('Bancada_morsa_terminal',(-.73,1.14,-1.47),(-.61,1.26,-1.41),dark);contact('Bancada_morsa_terminal','Bancada_morsa_fuso',2)
    b('Bancada_morsa_manivela',(-.69,1.06,-1.41),(-.65,1.34,-1.37),steel,.003);contact('Bancada_morsa_manivela','Bancada_morsa_terminal',2)
    # Low cabinet, closed doors are external presentation; no fake interior claim.
    on_floor('Armario_plinto',(.75,.16,-2.42),(2.15,.28,-1.72),dark)
    b('Armario_corpo',(.70,.28,-2.45),(2.20,1.08,-1.70),paint,.004);contact('Armario_corpo','Armario_plinto')
    b('Armario_tampo',(.66,1.08,-2.48),(2.24,1.14,-1.65),steel,.003);contact('Armario_tampo','Armario_corpo')
    for i,(left,right) in enumerate(((.74,1.43),(1.47,2.16))):
        name=f'Armario_porta_{i}';b(name,(left,.32,-1.70),(right,1.04,-1.675),paint,.002);contact(name,'Armario_corpo',2)
        pull=f'Armario_puxador_{i}';cx=right-.06 if i==0 else left+.06
        b(pull,(cx-.015,.68,-1.675),(cx+.015,.86,-1.635),dark,.002);contact(pull,name,2)
    # Four-post service shelf, not a pallet rack; boards sit on crossrails.
    for i,x in enumerate((2.0,3.4)):
        for j,z in enumerate((-.11,.51)):on_floor(f'Estante_poste_{i}_{j}',(x-.035,.16,z-.035),(x+.035,2.23,z+.035),paint)
    for k,y in enumerate((.40,.95,1.50,2.10)):
        for j,z in enumerate((-.11,.51)):
            rail=f'Estante_trilho_{k}_{j}';b(rail,(2.035,y-.055,z-.035),(3.365,y,z+.035),paint,.002)
            contact(rail,f'Estante_poste_0_{j}',0);contact(f'Estante_poste_1_{j}',rail,0)
        name=f'Estante_prateleira_{k}';b(name,(2.035,y,-.145),(3.365,y+.04,.545),steel,.002)
        for j in range(2):contact(name,f'Estante_trilho_{k}_{j}')
    def scrap_bin(prefix,x,z,y,w,d,h,support):
        t=.025;xl=x-w/2;xr=x+w/2;zl=z-d/2;zr=z+d/2
        b(prefix+'_fundo',(xl,y,zl),(xr,y+t,zr),binmat,.001);contact(prefix+'_fundo',support)
        parts=[('esquerda',(xl,y+t,zl),(xl+t,y+h,zr)),('direita',(xr-t,y+t,zl),(xr,y+h,zr)),('frente',(xl+t,y+t,zr-t),(xr-t,y+h,zr)),('tras',(xl+t,y+t,zl),(xr-t,y+h,zl+t))]
        for suffix,lo,hi in parts:
            b(prefix+'_'+suffix,lo,hi,binmat,.001);contact(prefix+'_'+suffix,prefix+'_fundo')
        for i in range(3):
            zz=z+(i-1)*d*.20;name=prefix+f'_sucata_{i}'
            b(name,(x-w*.30,y+t,zz-.017),(x+w*.30,y+t+.03,zz+.017),scrap,.002);contact(name,prefix+'_fundo')
    scrap_bin('Estante_caixa_0',2.35,.20,.44,.43,.42,.24,'Estante_prateleira_0')
    scrap_bin('Estante_caixa_1',3.05,.20,.99,.43,.42,.24,'Estante_prateleira_1')
    scrap_bin('Recipiente_chao',1.05,.85,.16,.75,.62,.45,'Piso')
    m.doc['asset']['copyright']='Original scripted workshop interior geometry; verified existing Poly Haven CC0 brick/concrete maps; no reference photo projected'
    m.doc['nodes'][0]['extras']={'scope':'static_cutaway_not_gameplay','dimensions':'artistic metres','floor_top':.16}
    target.parent.mkdir(parents=True,exist_ok=True)
    data=m.save(target)
    manifest=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    sources=[item for a in manifest['assets'] if a['asset_id'] in ('brick_wall_006','concrete_floor_worn_001') for item in a['maps'].values()]
    meta={'schema':1,'asset_id':'workshop_interior','owner':OWNER,'label':'Interior da oficina — corte de inspeção','sha256':hashlib.sha256(data).hexdigest(),'meshes':len(m.doc['meshes']),'triangles':m.triangles,'method':'local Python scripted geometry, existing GLB helper; Mixar reimport renders','scope':'static floor/two-wall cutaway, metal workbench/vise, low cabinet, service shelves and scrap bins','pieces':specs,'contacts':contacts,'floor_datum':0,'floor_top':.16,'sources':[{'path':s['path'],'sha256':s['sha256'],'declared_license':'CC0-1.0; project acquisition manifest'} for s in sources],'dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in [Path(__file__).resolve(),ROOT/'ferramentas/build_ak47_classic.py',ROOT/'ferramentas/soviet_housing/materials.py']],'limitations':['Original artistic dimensions; no certified engineering or exterior fit','Cabinet closed/static, no mechanical function','Cutaway walls are inspection presentation, not camera occlusion/gameplay','No collision, LODs, animation, icons or Godot integration']}
    target.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for r in claim['protected']:
        if sha(ROOT/r['path'])!=r['sha256']:raise RuntimeError('Protected source changed while building')
    print(json.dumps({'model':str(target),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':m.triangles},ensure_ascii=False))
    return meta


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=MODEL)
    args=parser.parse_args()
    build(args.output)
