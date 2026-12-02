"""Local original cosmetic workshop props. No external service or game edits.
Outputs are new targets only; same recipe supports independently rebuilt GLBs.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OWNER='workshop-shed-approved-follow-on-continuous-service'
ASSETS=ROOT/'assets/environment_3d/workshop_service_batch'
OUT=ROOT/'output/workshop-service-batch'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def preflight(design,target=None):
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
    if claim['asset_id']!='workshop_service_batch' or claim['owner']!=OWNER or manifest['owner']!=OWNER:raise RuntimeError('Foreign owner')
    item=next(i for i in manifest['items'] if i['id']==design)
    default=ASSETS/(item['stem']+'.glb')
    path=(target or default).resolve()
    if path!=default.resolve() and not path.is_relative_to((OUT/'rebuilds').resolve()):raise ValueError('Target outside owned roots')
    if path.suffix!='.glb':raise ValueError('Expected GLB target')
    for p in (path,path.with_suffix('.asset.json')):
        if p.exists():raise FileExistsError('Refuse overwrite: '+str(p))
    return manifest,item,path


class Author:
    def __init__(self):
        sys.path.insert(0,str(ROOT/'ferramentas'))
        from build_ak47_classic import GLB,unit,cross,sub,box,tube,triangulate
        self.unit,self.cross,self.sub=unit,cross,sub
        self.box,self.tube,self.triangulate=box,tube,triangulate
        self.m=GLB();self.m.doc['nodes'][0]['name']='Workshop_service_prop_original'
        self.raw_mesh=self.m.mesh;self.m.mesh=self.mesh
        self.pieces={};self.contacts=[];self.special=[]
        def rgb(h):
            v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
            return [c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in v]
        self.paint=self.m.material('Pintura_azul_ardosia',rgb('41616b'),.22,.66)
        self.steel=self.m.material('Aco_acetinado',rgb('969b9b'),.72,.43)
        self.dark=self.m.material('Aco_escuro',rgb('343b3d'),.45,.64)
        self.rubber=self.m.material('Borracha_escura',rgb('242727'),0,.90)
        self.light=self.m.material('Pintura_cinza_clara',rgb('9b9e98'),.18,.72)
    def mesh(self,name,faces,mat,parent=0):
        tris=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
        node=self.raw_mesh(name,tris,mat,parent)
        prim=self.m.doc['meshes'][self.m.doc['nodes'][node]['mesh']]['primitives'][0]
        uvs=[];tans=[]
        for tri in tris:
            n=self.unit(self.cross(self.sub(tri[1],tri[0]),self.sub(tri[2],tri[0])))
            axis=max(range(3),key=lambda k:abs(n[k]))
            u,v=(((0,0,1),(0,1,0)) if axis==0 else (((1,0,0),(0,0,1)) if axis==1 else ((1,0,0),(0,1,0))))
            local_uv=[(sum(p[k]*u[k] for k in range(3)),sum(p[k]*v[k] for k in range(3))) for p in tri]
            uvs.extend(local_uv)
            tangent=self.unit(tuple(u[k]-n[k]*sum(u[j]*n[j] for j in range(3)) for k in range(3)))
            w=1 if sum(self.cross(n,tangent)[k]*v[k] for k in range(3))>0 else -1
            if name=='Reservatorio_arredondado':
                # Oblique conical rings have skew projected UVs: derive the true
                # tangent rather than projecting the coordinate axis itself.
                e1=self.sub(tri[1],tri[0]);e2=self.sub(tri[2],tri[0]);d1=self.sub(local_uv[1],local_uv[0]);d2=self.sub(local_uv[2],local_uv[0]);det=d1[0]*d2[1]-d2[0]*d1[1]
                td=tuple((e1[k]*d2[1]-e2[k]*d1[1])/det for k in range(3))
                bd=tuple((e2[k]*d1[0]-e1[k]*d2[0])/det for k in range(3))
                tangent=self.unit(tuple(td[k]-n[k]*sum(td[j]*n[j] for j in range(3)) for k in range(3)))
                w=1 if sum(self.cross(n,tangent)[k]*bd[k] for k in range(3))>0 else -1
            tans.extend([(*tangent,w)]*3)
        prim['attributes']['TEXCOORD_0']=self.m.accessor(uvs,'VEC2',2)
        prim['attributes']['TANGENT']=self.m.accessor(tans,'VEC4',4)
        return node
    def b(self,name,lo,hi,mat,bevel=.002):
        if name in self.pieces:raise ValueError('Duplicate piece')
        size=[hi[k]-lo[k] for k in range(3)]
        if min(size)<=0:raise ValueError('Nonpositive solid '+name)
        self.pieces[name]={'shape':'box','min':lo,'max':hi}
        self.box(self.m,name,*[(hi[k]+lo[k])/2 for k in range(3)],*size,mat,bevel=min(bevel,.20*min(size)))
    def t(self,name,a,b,r,mat,inner=0,sides=48):
        self.pieces[name]={'shape':'tube' if inner else 'cylinder','a':a,'b':b,'radius':r,'inner_radius':inner,'sides':sides}
        self.tube(self.m,name,a,b,r,mat,sides=sides,inner=inner)
    def contact(self,child,support,axis=1):self.contacts.append({'child':child,'support':support,'axis':axis})
    def prism_x(self,name,left,right,poly,mat):
        # CCW in (y,z) gives +X, triangulate concave profile for both endcaps.
        area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
        if area<0:poly=poly[::-1]
        faces=[];rings=[[(x,y,z) for y,z in poly] for x in (left,right)]
        for ids in self.triangulate(poly):
            faces.extend([[rings[0][i] for i in ids[::-1]],[rings[1][i] for i in ids]])
        for i in range(len(poly)):
            j=(i+1)%len(poly);faces.append([rings[0][i],rings[0][j],rings[1][j],rings[1][i]])
        self.pieces[name]={'shape':'prism_x','left':left,'right':right,'profile':poly}
        self.mesh(name,faces,mat)


def trolley(a):
    a.b('Base',(-.39,.20,-.23),(.39,.23,.23),a.dark)
    a.b('Gabinete',(-.38,.23,-.22),(.38,.90,.22),a.paint,.004);a.contact('Gabinete','Base')
    a.b('Tampo',(-.40,.90,-.24),(.40,.94,.24),a.steel,.004);a.contact('Tampo','Gabinete')
    for k,(low,high) in enumerate(((.27,.39),(.41,.53),(.55,.67),(.69,.84))):
        name=f'Gaveta_{k}';a.b(name,(-.34,low,.22),(.34,high,.235),a.paint,.002);a.contact(name,'Gabinete',2)
        pull=f'Puxador_{k}';a.b(pull,(-.24,high-.039,.235),(.24,high-.017,.261),a.steel,.002);a.contact(pull,name,2)
    for i,x in enumerate((-.30,.30)):
        for j,z in enumerate((-.15,.15)):
            wheel=f'Roda_{i}_{j}';axle=f'Eixo_{i}_{j}'
            a.t(wheel,(x-.035,.085,z),(x+.035,.085,z),.085,a.rubber,inner=.025)
            a.t(axle,(x-.035,.085,z),(x+.035,.085,z),.025,a.steel)
            for side in (-1,1):
                lo=x-.055 if side<0 else x+.035;hi=x-.035 if side<0 else x+.055
                fork=f'Garfo_{i}_{j}_{side}';a.b(fork,(lo,.06,z-.020),(hi,.19,z+.020),a.dark,.001)
                if side<0:a.contact(axle,fork,0)
                else:a.contact(fork,axle,0)
            bridge=f'Garfo_ponte_{i}_{j}';a.b(bridge,(x-.055,.19,z-.025),(x+.055,.20,z+.025),a.dark,.001)
            for side in (-1,1):a.contact(bridge,f'Garfo_{i}_{j}_{side}')
            a.contact('Base',bridge)
            a.special.append({'kind':'wheel_axle','wheel':wheel,'axle':axle,'center':[x,.085,z],'radius':.085,'inner_radius':.025,'ground':0})
    for j,z in enumerate((-.15,.15)):
        a.b(f'Alca_suporte_{j}',(.38,.74,z-.02),(.49,.78,z+.02),a.dark);a.contact(f'Alca_suporte_{j}','Gabinete',0)
    a.b('Alca_barra',(.49,.74,-.17),(.53,.78,.17),a.steel)
    for j in range(2):a.contact('Alca_barra',f'Alca_suporte_{j}',0)


def washer(a):
    for i,x in enumerate((-.43,.43)):
        for j,z in enumerate((-.24,.24)):
            foot=f'Sapata_{i}_{j}';leg=f'Perna_{i}_{j}'
            a.b(foot,(x-.055,0,z-.055),(x+.055,.04,z+.055),a.rubber)
            a.b(leg,(x-.03,.04,z-.03),(x+.03,.84,z+.03),a.paint);a.contact(leg,foot)
    a.b('Cuba_fundo',(-.5,.84,-.30),(.5,.88,.30),a.steel,.003)
    for i in range(2):
        for j in range(2):a.contact('Cuba_fundo',f'Perna_{i}_{j}')
    for name,lo,hi in [('Cuba_esquerda',(-.5,.88,-.30),(-.47,1.08,.30)),('Cuba_direita',(.47,.88,-.30),(.5,1.08,.30)),('Cuba_frente',(-.47,.88,.27),(.47,1.08,.30)),('Cuba_fundo_vertical',(-.47,.88,-.30),(.47,1.08,-.27))]:
        a.b(name,lo,hi,a.steel,.002);a.contact(name,'Cuba_fundo')
    # Service spout, visibly fixed to the rear wall; no liquid/hose simulation.
    a.b('Tubo_suporte',(.32,1.08,-.30),(.36,1.40,-.27),a.dark);a.contact('Tubo_suporte','Cuba_fundo_vertical')
    a.b('Tubo_horizontal',(.32,1.40,-.30),(.36,1.44,-.04),a.dark);a.contact('Tubo_horizontal','Tubo_suporte')
    a.b('Bico_cosmetico',(.32,1.34,-.08),(.36,1.40,-.04),a.steel);a.contact('Tubo_horizontal','Bico_cosmetico')
    # Small control enclosure attached to right side, no labels or claims.
    a.b('Caixa_servico',(.5,.90,-.22),(.64,1.03,.02),a.paint,.003);a.contact('Caixa_servico','Cuba_direita',0)
    a.b('Botao_sem_texto',(.64,.945,-.12),(.66,.985,-.08),a.dark,.003);a.contact('Botao_sem_texto','Caixa_servico',0)
    a.special.append({'kind':'basin','bottom':'Cuba_fundo','wall_names':['Cuba_esquerda','Cuba_direita','Cuba_frente','Cuba_fundo_vertical'],'interior_rect':[-.44,.44,-.24,.24],'bottom_top':.88,'rim_top':1.08})


def compressor(a):
    cy=.50;r=.24;n=48
    # Convex ring loft, with hemispherical-like rounded ends and true poles.
    rings=[]
    for x,rr in [(-.772,.092),(-.720,.170),(-.642,.2217),(-.55,r),(.55,r),(.642,.2217),(.720,.170),(.772,.092)]:
        rings.append([(x,cy+rr*math.cos(i*math.tau/n),rr*math.sin(i*math.tau/n)) for i in range(n)])
    faces=[]
    for a_ring,b_ring in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n
            # Correct outward winding for +X sweep.
            faces.append([a_ring[i],a_ring[j],b_ring[j],b_ring[i]])
    lp=(-.790,cy,0);rp=(.790,cy,0)
    for i in range(n):
        j=(i+1)%n;faces.append([lp,rings[0][j],rings[0][i]]);faces.append([rp,rings[-1][i],rings[-1][j]])
    # Reconcile each face against the convex tank center; no inferred normal flip.
    center=(0,cy,0)
    for face in faces:
        normal=a.cross(a.sub(face[1],face[0]),a.sub(face[2],face[0]));fc=[sum(p[k] for p in face)/len(face)-center[k] for k in range(3)]
        if sum(normal[k]*fc[k] for k in range(3))<0:face.reverse()
    a.mesh('Reservatorio_arredondado',faces,a.paint)
    a.pieces['Reservatorio_arredondado']={'shape':'rounded_tank','center':[0,cy,0],'radius':r,'core_left':-.55,'core_right':.55,'sides':n}
    for i,x in enumerate((-.35,.35)):
        a.b(f'Sapata_{i}',(x-.15,0,-.22),(x+.15,.05,.22),a.rubber,.003)
        arc=[(cy+r*math.cos(t),r*math.sin(t)) for t in [j*math.tau/n for j in range(20,29)]]
        # Top profile follows the same lower octagonal-sector vertices as the tank.
        loz=min(p[1] for p in arc);hiz=max(p[1] for p in arc)
        poly=[(.05,loz),(.05,hiz)]+sorted(arc,key=lambda p:p[1],reverse=True)
        name=f'Berco_inferior_{i}';a.prism_x(name,x-.08,x+.08,poly,a.dark);a.contact(name,f'Sapata_{i}')
        a.special.append({'kind':'tank_saddle','support':name,'tank':'Reservatorio_arredondado','side':'below','x_range':[x-.08,x+.08],'cy':cy,'radius':r,'indices':list(range(20,29)),'sides':n})
    arc=[(cy+r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n)) for j in range(-6,7)]
    loz=min(p[1] for p in arc);hiz=max(p[1] for p in arc)
    poly=sorted(arc,key=lambda p:p[1])+[(.84,hiz),(.84,loz)]
    a.prism_x('Plataforma_superior',-.40,.40,poly,a.dark)
    a.special.append({'kind':'tank_saddle','support':'Plataforma_superior','tank':'Reservatorio_arredondado','side':'above','x_range':[-.40,.40],'cy':cy,'radius':r,'indices':list(range(-6,7)),'sides':n})
    a.b('Carenagem',(-.36,.84,-.16),(.02,1.12,.16),a.light,.012);a.contact('Carenagem','Plataforma_superior')
    a.b('Motor_cosmetico',(.10,.84,-.12),(.36,1.05,.12),a.dark,.010);a.contact('Motor_cosmetico','Plataforma_superior')
    a.b('Ligacao_cosmetica',(.02,.91,-.04),(.10,.97,.04),a.steel,.003);a.contact('Ligacao_cosmetica','Carenagem',0);a.contact('Motor_cosmetico','Ligacao_cosmetica',0)
    for i in range(5):
        x=-.30+i*.055;name=f'Aleta_{i}'
        a.b(name,(x,.90,.16),(x+.018,1.04,.17),a.dark,.001);a.contact(name,'Carenagem',2)
    a.b('Conexao_tubo',(.36,.91,-.025),(.42,.96,.025),a.steel);a.contact('Conexao_tubo','Motor_cosmetico',0)
    a.b('Tubo_vertical',(.38,.96,-.02),(.42,1.08,.02),a.steel);a.contact('Tubo_vertical','Conexao_tubo')
    a.b('Tampa_tubo',(.37,1.08,-.03),(.43,1.11,.03),a.dark);a.contact('Tampa_tubo','Tubo_vertical')


def build(design,target=None):
    manifest,item,path=preflight(design,target)
    a=Author();{'workshop_tool_trolley':trolley,'workshop_parts_washer':washer,'workshop_air_compressor':compressor}[design](a)
    a.m.doc['asset']['copyright']='Original cosmetic workshop geometry and analytical PBR materials; no logos, functional internals or external assets'
    a.m.doc['nodes'][0]['name']=design
    path.parent.mkdir(parents=True,exist_ok=True);raw=a.m.save(path)
    meta={'schema':1,'id':design,'asset_id':design,'owner':OWNER,'label':item['label'],'sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(a.m.doc['meshes']),'triangles':a.m.triangles,'pieces':a.pieces,'contacts':a.contacts,'special':a.special,'sources':[],'materials':'analytical core glTF metallic/roughness, no image maps','method':'local original scripted geometry; Mixar reimport for inspection','dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in [Path(__file__).resolve(),ROOT/'ferramentas/build_ak47_classic.py']],'status':'authored_technical_review_pending','limitations':['Artistic dimensions, not engineering or product clone','Static cosmetic components, no mechanical function, fluids, animation or gameplay','Human appearance, Godot, collision, LOD and integration pending']}
    path.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'design':design,'model':str(path),'sha256':meta['sha256'],'meshes':meta['meshes'],'triangles':meta['triangles']},ensure_ascii=False))
    return meta


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('design',choices=['workshop_tool_trolley','workshop_parts_washer','workshop_air_compressor']);parser.add_argument('--output',type=Path)
    args=parser.parse_args();build(args.design,args.output)
