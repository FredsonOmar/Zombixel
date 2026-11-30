"""Original static conveyor, scripted Mixar/bpy; artistic metres, Z up.
Fresh Mixar --python build.py -- --output output/industrial-inclined-conveyor/....glb
"""
from pathlib import Path
import argparse,hashlib,json,math,sys
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-inclined-conveyor'

def guard():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    production=json.loads((HERE/'production.json').read_text(encoding='utf8'))
    assert claim['asset_id']==production['asset_id']=='industrial_inclined_conveyor'
    assert claim['owner']==production['owner']=='fuel-market-urban-industrial-follow-on'
    assert claim['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and claim['token']
    return claim['token']

def main():
    identity=guard();parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);destination=Path(args.output).resolve()
    assert destination.is_relative_to(OUT.resolve()) and destination.suffix=='.glb'
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    sources=[]
    def material(name,color,metal,rough):
        mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        for slot,value in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough)]:bsdf.inputs[slot].default_value=value
        return mat
    steel=material('Muted green painted steel',(.15,.21,.18),.62,.63)
    hardware=material('Dark structural steel',(.19,.22,.22),.78,.55)
    rubber=material('Matte charcoal rubber',(.027,.032,.030),0,.89)
    concrete=material('Existing worn concrete',(.52,.52,.5),0,.85)
    record=next(row for row in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets'] if row['asset_id']=='concrete_floor_worn_001')
    bsdf=concrete.node_tree.nodes.get('Principled BSDF')
    for suffix,role,slot,space in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
        path=ROOT/'assets/residential_quality/textures/concrete_floor_worn_001'/('concrete_floor_worn_001_'+suffix+'_1k.jpg')
        digest=hashlib.sha256(path.read_bytes()).hexdigest();assert digest==record['maps'][role]['sha256']
        sources.append({'path':path.relative_to(ROOT).as_posix(),'sha256':digest,'role':role,'license':'CC0-1.0; existing Poly Haven provenance'})
        tex=concrete.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.image.colorspace_settings.name=space
        if slot:concrete.node_tree.links.new(tex.outputs['Color'],bsdf.inputs[slot])
        else:
            normal=concrete.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.30
            concrete.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']);concrete.node_tree.links.new(normal.outputs['Normal'],bsdf.inputs['Normal'])
    slope=.25;scale=math.sqrt(1+slope*slope)
    u=Vector((1/scale,0,slope/scale));v=Vector((0,1,0));n=Vector((-slope/scale,0,1/scale))
    def center(x):return Vector((x,0,1.7+(x+3)*slope))
    def mesh(name,verts,faces,mat):
        data=bpy.data.meshes.new(name);data.from_pydata([tuple(p) for p in verts],[],faces);data.update()
        obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);data.materials.append(mat)
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.normal_update();uv=bm.loops.layers.uv.new('UVMap')
        for face in bm.faces:
            axis=max(range(3),key=lambda k:abs(face.normal[k]));axes=[k for k in range(3) if k!=axis]
            for loop in face.loops:loop[uv].uv=(loop.vert.co[axes[0]],loop.vert.co[axes[1]])
        bm.to_mesh(data);bm.free();data.update();return obj
    boxfaces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    def prism(name,poly,axis0,axis1,mat):
        # XZ section extruded along Y, four-vertex convex profile.
        return mesh(name,[(x,y,z) for y in (axis0,axis1) for x,z in poly],boxfaces,mat)
    def oriented_box(name,c,axes,dims,mat):
        a,b,d=[Vector(axis)*size/2 for axis,size in zip(axes,dims)]
        corners=[c-a-b-d,c+a-b-d,c+a+b-d,c-a+b-d,c-a-b+d,c+a-b+d,c+a+b+d,c-a+b+d]
        return mesh(name,corners,boxfaces,mat)
    def box(name,c,dims,mat):return oriented_box(name,Vector(c),(Vector((1,0,0)),v,Vector((0,0,1))),dims,mat)
    def cylinder(name,c,r,width,mat,segments=32):
        verts=[c+v*y+u*(r*math.cos(t*2*math.pi/segments))+n*(r*math.sin(t*2*math.pi/segments)) for y in (-width/2,width/2) for t in range(segments)]
        faces=[tuple(range(segments-1,-1,-1)),tuple(range(segments,segments*2))]
        faces += [(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
        return mesh(name,verts,faces,mat)
    length=6*scale
    oriented_box('Belt_Top',center(0)+n*.39,(u,v,n),(length,1.16,.08),rubber)
    oriented_box('Belt_Return',center(0)-n*.39,(u,v,n),(length,1.16,.08),rubber)
    # Continuous volumetric semicircular wrap, not a painted end or solid disk.
    for end,x,angles in [('Low',-3,(math.pi/2,3*math.pi/2)),('High',3,(-math.pi/2,math.pi/2))]:
        count=24;vertices=[]
        for y in (-.58,.58):
            for radius in (.35,.43):
                vertices += [center(x)+v*y+radius*(u*math.cos(angles[0]+i*(angles[1]-angles[0])/count)+n*math.sin(angles[0]+i*(angles[1]-angles[0])/count)) for i in range(count+1)]
        k=count+1;faces=[]
        for i in range(count):
            faces += [(i,i+1,k+i+1,k+i),(2*k+i,3*k+i,3*k+i+1,2*k+i+1),
                      (i,2*k+i,2*k+i+1,i+1),(k+i,k+i+1,3*k+i+1,3*k+i)]
        faces += [(0,k,3*k,2*k),(count,2*k+count,3*k+count,k+count)]
        mesh('Belt_End_'+end,vertices,faces,rubber)
        cylinder('Drum_'+end,center(x),.35,1.28,hardware,48)
        cylinder('Axle_'+end,center(x),.045,1.76,hardware,24)
    for side,y in [('Left',-.78),('Right',.78)]:
        oriented_box('Rail_'+side,center(0)+v*y,(u,v,n),(6.28*scale,.16,.20),steel)
    for end,x in [('Low',-2.15),('High',2.15)]:
        oriented_box('Crossmember_'+end,center(x)-n*.05,(u,v,n),(.20,1.40,.10),steel)
        for side,y in [('Left',-.78),('Right',.78)]:
            suffix=end+'_'+side
            box('Foot_'+suffix,(x,y,.125),(.65,.60,.25),concrete)
            box('Footplate_'+suffix,(x,y,.275),(.28,.28,.05),hardware)
            top=lambda xx:1.7+(xx+3)*slope-.10*scale
            prism('Support_'+suffix,[(x-.08,.30),(x+.08,.30),(x+.08,top(x+.08)),(x-.08,top(x-.08))],y-.08,y+.08,steel)
        # Diagonal is a flat closed plate, with vertical mitres to column faces.
        ztop=1.7+(x+3)*slope-.42
        poly=[(-.70,.55),(.70,ztop-.15),(.70,ztop),(-.70,.70)]
        # Poly above is YZ, extruded along X; use a permuted XZ prism.
        verts=[(xx,y,z) for xx in (x-.04,x+.04) for y,z in poly]
        mesh('Brace_'+end,verts,boxfaces,steel)
    for index,x in enumerate((-1.7,-.85,0,.85,1.7)):
        c=center(x)+n*.24
        cylinder('Roller_'+str(index),c,.11,1.28,hardware,32)
        # Ends project beyond the bearing face instead of leaving coplanar caps.
        cylinder('RollerAxle_'+str(index),c,.025,1.78,hardware,20)
        for side,y in [('Left',-.78),('Right',.78)]:
            oriented_box('RollerBracket_'+str(index)+'_'+side,center(x)+v*y+n*.17,(u,v,n),(.12,.16,.14),steel)
    assert guard()==identity
    destination.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_tangents=True,export_yup=True)
    assert guard()==identity
    destination.with_suffix('.build.json').write_text(json.dumps({'sources':sources,'design':'Original cosmetic static conveyor; no engineering or operation','author_axes':'X travel, Y width, Z up'},indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
