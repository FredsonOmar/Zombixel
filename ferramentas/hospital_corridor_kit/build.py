"""Reproducible original modular corridor geometry; Y-up, meters."""
import sys, json, hashlib, struct, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'ferramentas'),str(ROOT/'ferramentas/soviet_housing')]
from build_ak47_classic import GLB, box
from materials import add_surface, tinted_scan, source_records
OUT=ROOT/'assets/environment_3d/hospital_corridor_kit'
SETS={'straight':[(0,-1),(0,1)],'corner_L':[(0,-1),(1,0)],'junction_T':[(0,-1),(-1,0),(1,0)],'cross':[(0,-1),(0,1),(-1,0),(1,0)]}
DIRS=[(0,-1),(0,1),(-1,0),(1,0)]

def tangents(m):
    # Existing face-local UVs are planar; derive handed basis from the first triangle per face.
    def unpack(a):
        ac=m.doc['accessors'][a]; view=m.doc['bufferViews'][ac['bufferView']]; n={'SCALAR':1,'VEC2':2,'VEC3':3}[ac['type']]; typ='f' if ac['componentType']==5126 else 'I'
        data=struct.unpack_from('<'+typ*(n*ac['count']),m.data,view['byteOffset']); return [data[i:i+n] for i in range(0,len(data),n)]
    for mesh in m.doc['meshes']:
        p=mesh['primitives'][0]; a=p['attributes']; pos=unpack(a['POSITION']); uv=unpack(a['TEXCOORD_0']); ns=unpack(a['NORMAL']); ids=[x[0] for x in unpack(p['indices'])]; ts=[None]*len(pos)
        for i in range(0,len(ids),3):
            x,y,z=ids[i:i+3]; e1=[pos[y][j]-pos[x][j] for j in range(3)]; e2=[pos[z][j]-pos[x][j] for j in range(3)]; du1,dv1=[uv[y][j]-uv[x][j] for j in range(2)]; du2,dv2=[uv[z][j]-uv[x][j] for j in range(2)]; det=du1*dv2-du2*dv1
            if abs(det)<1e-12: raise ValueError('degenerate UV')
            t=[(e1[j]*dv2-e2[j]*dv1)/det for j in range(3)]; b=[(e2[j]*du1-e1[j]*du2)/det for j in range(3)]; l=math.sqrt(sum(v*v for v in t)); t=[v/l for v in t]; n=ns[x]; c=(n[1]*t[2]-n[2]*t[1],n[2]*t[0]-n[0]*t[2],n[0]*t[1]-n[1]*t[0]); w=1 if sum(c[j]*b[j] for j in range(3))>=0 else -1
            for k in (x,y,z): ts[k]=(*t,w)
        a['TANGENT']=m.accessor(ts,'VEC4',4)

def build(name,arms):
    m=GLB(); m.doc['nodes'][0]['name']='Hospital corridor '+name; m.doc['asset']['copyright']='Original scripted geometry; Poly Haven CC0 textures, see PROVENANCE.json'
    wall=add_surface(m,'Hospital plaster','white_plaster_02',albedo=tinted_scan('white_plaster_02',(188,190,181),.48),normal_strength=.3)
    floor=add_surface(m,'Worn mineral floor','concrete_floor_worn_001',normal_strength=.3)
    trim=m.material('Sage wall protection',(.25,.33,.30),0,.7); base=m.material('Dark skirting',(.14,.18,.17),0,.76); light=m.material('Unlit opal fixture',(.73,.76,.71),0,.48); frame=m.material('Fixture frame',(.25,.29,.28),.25,.6)
    def B(n,x,y,z,sx,sy,sz,mat): box(m,n,x,y,z,sx,sy,sz,mat,bevel=.002)
    cells={(0,0),*arms}; ends={}
    for x,z in sorted(cells):
        # Square-edged slabs share boundaries exactly, including module mouths.
        x0,x1=3*x-1.5,3*x+1.5; z0,z1=3*z-1.5,3*z+1.5; y0,y1=-.2,0
        m.mesh('floor slab',[[ (x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],[(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],[(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],[(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],[(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)]],floor)
        for dx,dz in DIRS:
            if (x+dx,z+dz) in cells: continue
            # Outer end of an arm is a 3 m unobstructed open mouth.
            if (x,z)!=(0,0) and (dx,dz)==(x,z): continue
            cx=3*x+1.5*dx; cz=3*z+1.5*dz; sx=.16 if dx else 3; sz=3 if dx else .16
            B('wall',cx,1.5,cz,sx,3,sz,wall)
            for sign in (-1,1):
                point=(cx+sign*1.5*dz,cz+sign*1.5*dx)
                ends.setdefault(point,set()).add('x' if dx else 'z')
            # Interior wall-mounted elements, all supported by the wall face.
            for y,h,depth,material,label in [(.14,.28,.04,base,'skirting'),(.95,.18,.07,trim,'protection rail'),(2.58,.14,.09,frame,'fixture frame'),(2.58,.075,.105,light,'unlit fixture')]:
                length=1.05 if label.startswith('fixture') or label.startswith('unlit') else 2.98
                B(label,cx-dx*(.08+depth/2),y,cz-dz*(.08+depth/2),depth if dx else length,h,length if dx else depth,material)
    for (x,z),axes in sorted(ends.items()):
        if len(axes)==2: B('corner junction',x,1.502,z,.18,3.004,.18,wall)
    tangents(m); path=OUT/(name+'.glb'); payload=m.save(path)
    return {'file':path.name,'sha256':hashlib.sha256(payload).hexdigest(),'triangles':m.triangles,'meshes':len(m.doc['meshes']),'arms':arms}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    records=[build(name,arms) for name,arms in SETS.items()]
    src=[x for x in source_records() if x['asset_id'] in ('white_plaster_02','concrete_floor_worn_001')]
    (OUT/'PROVENANCE.json').write_text(json.dumps({'geometry':'Original script-authored; dimensions are artistic proposals, no exact building reference','unit':'meter','cell_size':3,'mouth_width':3,'mouth_height':3,'module_extent_from_center':4.5,'floor_top':0,'floor_bottom':-.2,'connections':'translate adjacent centers 9 m along matching arms; rotate around Y in 90 degree increments; floor slabs meet, no overlap','textures':'Poly Haven CC0; source albedo/normal/roughness; plaster albedo tinted, roughness packed into glTF green and metal zero in blue; source bytes verified at build','sources':src,'models':records,'scope':'Open topped, fixtures unlit, no collision, LOD, engine import or runtime integration'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(records,indent=2))
if __name__=='__main__': main()
