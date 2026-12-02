"""Locally authored concrete boat slipway. Mixar --python build.py -- round-a|round-b."""
from pathlib import Path
import sys,json,hashlib,struct
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/boat-launch-slipway'; OWNER='bus-guardhouse-dock-gantry-continuous'; NAME='rampa_barcos.glb'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
    if (claim.get('asset_id'),claim.get('owner'))!=('boat_launch_slipway',OWNER) or claim.get('status') not in ('reserved','delivered_pending_visual_review'): raise ValueError('Invalid ownership')
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)!=1 or args[0] not in ('round-a','round-b'): raise ValueError('Expected round-a or round-b')
    model=OUT/args[0]/NAME; model.parent.mkdir(parents=True,exist_ok=True)
    if model.exists(): raise FileExistsError(model)
    import bpy,bmesh
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def mat(name,col,rough,metal=0):
        m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
        return m
    concrete=mat('Concrete warm grey',(.43,.43,.40),.91); edge=mat('Concrete curb',(.49,.48,.44),.87); metal=mat('Weathered dark metal',(.10,.12,.12),.65,.75)
    def prism(name,x0,x1,profile,material):
        # profile clockwise in yz. End caps triangulated using bmesh concave-aware method.
        n=len(profile); verts=[(x,y,z) for x in (x0,x1) for y,z in profile]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update(); ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);mesh.materials.append(material)
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
        return ob
    # Cross-section profile: z top rises 0.125 per metre along +Y.
    # The 24 transverse cuts are genuine shallow trapezoidal valleys in the solid.
    top=[(-4,.2)]
    for i in range(1,25):
        y=-4+i*8/25
        for dy,dz in ((-.045,0),(-.025,-.025),(.025,-.025),(.045,0)):
            q=y+dy; top.append((q,.7+.125*q+dz))
    top.append((4,1.2))
    prism('Deck',-2,2,[(-4,0),(4,0)]+list(reversed(top)),concrete)
    def top_at(y):
        for (a,za),(b,zb) in zip(top,top[1:]):
            if a-1e-9<=y<=b+1e-9:return za+(zb-za)*(y-a)/(b-a)
        raise ValueError('Outside deck profile')
    for s in (-1,1):
        x0,x1=((-2,-1.78) if s<0 else (1.78,2))
        # The underside follows every groove, not merely the nominal slope.
        # This closes the old visible 25 mm slots below both side guides.
        prism('Curb '+str(s),x0,x1,top+[(4,1.43),(-4,.43)],edge)
        x=s*1.43; y0,y1=3.2,3.8
        bottom=[(y0,top_at(y0))]+[(y,z) for y,z in top if y0<y<y1]+[(y1,top_at(y1))]
        prism('Pad '+str(s),x-.24,x+.24,bottom+[(y1,1.27),(y0,1.27)],edge)
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.105,depth=.38,location=(x,3.5,1.46));o=bpy.context.object;o.name='Bollard '+str(s);o.data.materials.append(metal)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_yup=True,export_apply=True,export_tangents=False)
    raw=model.read_bytes(); jlen=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jlen])
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    meta={'id':'boat_launch_slipway','owner':OWNER,'label':'Rampa de lançamento de barcos','sha256':sha(model),'meshes':len(doc['meshes']),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':sha(Path(__file__)),'visual_approval':False,'method':'Geometria original Mixar/bpy local; materiais analíticos uniformes, sem texturas','scope':'Rampa inclinada com 24 sulcos transversais geométricos, guias e dois cabeços cosméticos; sem água, barco, terreno ou engenharia funcional.'}
    write(model.with_suffix('.asset.json'),meta)
    other=OUT/('round-b' if args[0]=='round-a' else 'round-a')/NAME
    if other.exists():
        om=json.loads(other.with_suffix('.asset.json').read_text(encoding='utf-8'))
        if om['recipe_sha256']!=sha(Path(__file__)) or om['sha256']!=sha(other): raise ValueError('Stale other round')
        a,b=sha(OUT/'round-a'/NAME),sha(OUT/'round-b'/NAME)
        deps=[Path(__file__),HERE/'test_assets.py',HERE/'test_seating.py',HERE/'render.py',ROOT/'ferramentas/industrial_gantry_crane/validation.py',ROOT/'ferramentas/cemetery_columbarium/test_assets.py']
        write(OUT/'determinism.json',{'round_a':a,'round_b':b,'identical':a==b,'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in deps}})
        if a!=b: raise ValueError('Non deterministic')
    print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__': main()
