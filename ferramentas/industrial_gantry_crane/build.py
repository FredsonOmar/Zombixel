"""Static original portal-crane exterior. Mixar/bpy art, not engineering CAD.
Builds into staging by default; explicit publication is separate.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import struct
import sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-gantry-crane'
OWNER='bus-shelter-guardhouse-loading-dock-sequence'


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    claim=json.loads((HERE/'ownership.json').read_text())
    if claim['owner']!=OWNER or claim['asset_id']!='industrial_gantry_crane' or claim['status'] not in ('reserved','delivered_pending_visual_review'):
        raise ValueError('Unsupported production owner/status')
    model=OUT/'staging/guindaste_portico.glb'
    model.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    records={a['asset_id']:a for a in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}
    sources=[]
    def material(name,color,metal=0,rough=.7,source=None):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=(*color,1);shader.inputs['Metallic'].default_value=metal;shader.inputs['Roughness'].default_value=rough
        if source:
            for role,slot in [('diffuse','Base Color'),('roughness','Roughness'),('normal_opengl',None)]:
                record=records[source]['maps'][role];p=ROOT/record['path'];digest=hashlib.sha256(p.read_bytes()).hexdigest()
                if digest!=record['sha256']:raise ValueError('PBR source hash changed: '+str(p))
                sources.append({'path':record['path'],'sha256':digest,'role':role,'license':records[source]['license'],'asset_page':records[source]['asset_page'],'authors':records[source]['authors']})
                t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(p),check_existing=True);t.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
                if slot:m.node_tree.links.new(t.outputs['Color'],shader.inputs[slot])
                else:
                    n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.25;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],shader.inputs['Normal'])
        return m
    concrete=material('Concreto suporte PBR',(.45,.46,.44),source='concrete_floor_worn_001')
    paint=material('Aço pintado ocre industrial',(.50,.30,.055),.50,.62)
    steel=material('Aço estrutural grafite',(.065,.085,.08),.75,.55)
    bright=material('Aço de roda e ferragem',(.29,.32,.30),.85,.4)
    cable=material('Cabo escuro',(.045,.05,.048),.65,.6)
    housing=material('Carcaça da talha',(.20,.25,.22),.55,.65)
    def box(name,loc,size,mat,bevel=.008):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        if bevel and max(size)/min(size)<80:
            mod=o.modifiers.new('Pequeno chanfro','BEVEL');mod.width=min(bevel,min(size)*.18);mod.segments=2;bpy.ops.object.modifier_apply(modifier=mod.name)
        return o
    def rod(name,a,b,r,mat,segments=16):
        a,b=Vector(a),Vector(b);bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=r,depth=(b-a).length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
    def beam(name,a,b,w,d,mat):
        a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(w,d,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
    for x in (-3.4,3.4):
        box('Base de trilho',(x,0,.09),(.58,7,.18),concrete,.015)
        box('Patim trilho',(x,0,.205),(.26,7,.05),bright,0)
        box('Alma trilho',(x,0,.29),(.065,7,.12),steel,0)
        box('Cabeça trilho',(x,0,.375),(.12,7,.05),bright,0)
        for y in (-3.2,-2.2,-1.1,0,1.1,2.2,3.2):
            box('Grampo trilho',(x,y,.235),(.34,.09,.045),steel,.003)
        box('Longarina do carro',(x,0,.86),(.44,3.5,.20),paint)
        for y in (-1.55,-1.15,1.15,1.55):
            rod('Roda sobre trilho',(x-.095,y,.58),(x+.095,y,.58),.18,bright,24)
            rod('Cubo roda',(x-.135,y,.58),(x+.135,y,.58),.07,steel)
            for dx in (-.16,.16):
                box('Placa mancal',(x+dx,y,.71),(.045,.22,.28),steel,.004)
        # A frames: diagonal legs converge at the upper-beam supports.
        for y in (-1.36,1.36):
            beam('Perna do pórtico',(x,y,.96),(x,0,6.35),.21,.24,paint)
            box('Chapa apoio perna',(x,y,.96),(.39,.40,.06),bright)
            for dx in (-.12,.12):
                rod('Parafuso chapa',(x+dx,y-.10,.99),(x+dx,y-.10,1.025),.026,bright,12)
        beam('Travessa quadro',(x,-1.05,2.15),(x,1.05,2.15),.12,.15,paint)
        beam('Contravento quadro',(x,-1.05,2.15),(x,.23,5.4),.06,.065,steel)
        beam('Contravento quadro',(x,1.05,2.15),(x,-.23,5.4),.06,.065,steel)
        box('Capitel pórtico',(x,0,6.365),(.52,.64,.09),bright)
        # Small buffers terminate cosmetic travel without control/physics claims.
        for y in (-3.30,3.30):
            box('Batente trilho',(x,y,.55),(.35,.20,.3),steel)
    # Top I-beam: separate flange/web intervals butt without coplanar overlaps.
    box('Mesa inferior viga',(0,0,6.46),(8.0,.58,.10),paint)
    box('Alma viga',(0,0,6.74),(8.0,.10,.46),paint,0)
    box('Mesa superior viga',(0,0,7.02),(8.0,.64,.10),paint)
    for x in (-3.9,-3.4,-2.5,-1.5,-.5,.5,1.5,2.5,3.4,3.9):
        for y in (-.16,.16):box('Enrijecedor viga',(x,y,6.74),(.055,.20,.46),steel,.003)
    for x in (-3.7,3.7):
        for y in (-1,1):
            beam('Escora lateral',(x*.92,y*.50,4.9),(x*.81,0,6.41),.085,.085,steel)
    # Trolley straddles the lower flange. Cosmetic wheels and suspended drum.
    for x in (.05,1.05):
        rod('Eixo carrinho',(x,-.42,6.575),(x,.42,6.575),.026,bright)
        for y in (-.18,.18):
            rod('Roda carrinho',(x,y-.055,6.575),(x,y+.055,6.575),.065,bright,16)
            box('Suporte roda carrinho',(x,y*2.1,6.39),(.16,.07,.40),steel)
    box('Chassi carrinho',(.55,0,6.13),(1.28,.94,.16),steel)
    box('Corpo talha',(.55,0,5.91),(.95,.66,.34),housing,.025)
    rod('Tambor talha',(.13,0,5.89),(.97,0,5.89),.21,bright,32)
    rod('Motor talha',(1.03,0,5.89),(1.29,0,5.89),.16,housing,24)
    for x in (.25,.85):
        rod('Cabo suspenso',(x,0,5.75),(x,0,4.16),.016,cable,12)
    box('Bloco inferior talha',(.55,0,4.16),(.72,.28,.30),paint,.024)
    for x in (.25,.85):
        rod('Polia bloco',(x,-.18,4.19),(x,.18,4.19),.105,bright,20)
    rod('Pescoço gancho',(.55,0,4.01),(.55,0,3.90),.065,bright,20)
    # Open curved hook, not a solid torus. Sweep a variable radius along C path.
    cx,cz=.55,3.56;radius=.34;segments=40;sides=12
    # Start at upper left and finish at upper right, leaving a real open mouth.
    angles=[math.radians(90+285*i/segments) for i in range(segments+1)]
    vertices=[];faces=[]
    for i,theta in enumerate(angles):
        tube=.068*(1-.55*(i/segments)**3)
        center=Vector((cx+radius*math.cos(theta),0,cz+radius*math.sin(theta)))
        radial=Vector((math.cos(theta),0,math.sin(theta)))
        for j in range(sides):
            a=2*math.pi*j/sides;v=center+radial*(tube*math.cos(a))+Vector((0,tube*math.sin(a),0));vertices.append(tuple(v))
    for i in range(segments):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides;c=(i+1)*sides+(j+1)%sides;d=(i+1)*sides+j;faces.append((a,b,c,d))
    faces.append(tuple(reversed(range(sides))));faces.append(tuple(segments*sides+j for j in range(sides)))
    mesh=bpy.data.meshes.new('Gancho aberto varrido');mesh.from_pydata(vertices,[],faces);mesh.update()
    ob=bpy.data.objects.new('Gancho aberto',mesh);bpy.context.collection.objects.link(ob);ob.data.materials.append(bright)
    # Recalculate closed-object normals before UV projection.
    bpy.context.view_layer.update()
    for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap');scale=2 if o.active_material==concrete else 1
        for f in o.data.polygons:
            n=(o.matrix_world.to_3x3()@f.normal).normalized()
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                # Dominant normal axis guarantees nonzero projected triangle UV area.
                axis=max(range(3),key=lambda a:abs(n[a]));uv.data[li].uv=(p.y/scale,p.z/scale) if axis==0 else ((p.x/scale,p.z/scale) if axis==1 else (p.x/scale,p.y/scale))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    # Guarded per-artifact correction of a measured exporter handedness defect.
    spec=importlib.util.spec_from_file_location('_crane_basis',ROOT/'ferramentas/loading_dock/check_tangent_basis.py');basis=importlib.util.module_from_spec(spec);spec.loader.exec_module(basis)
    before=basis.check(model)
    if before['wrong_t_direction'] or before['degenerate_uv_triangles']:raise ValueError('Source UV/tangent direction invalid')
    fixed=0
    if before['wrong_w_sign']:
        if before['wrong_w_sign']!=before['checked_corner_samples']:raise ValueError('Mixed tangent handedness; investigate per primitive')
        raw=bytearray(model.read_bytes());jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binstart=28+jl
        for ai in sorted({p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}):
            a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']]
            if a['componentType']!=5126 or a['type']!='VEC4':raise ValueError('Unsupported tangent layout')
            start=binstart+v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',16)
            for i in range(a['count']):
                at=start+i*stride+12;value=struct.unpack_from('<f',raw,at)[0];struct.pack_into('<f',raw,at,-value)
            fixed+=1
        model.write_bytes(raw)
    after=basis.check(model)
    if any(after[k] for k in ('wrong_t_direction','wrong_w_sign','degenerate_uv_triangles')):raise ValueError('Final tangent basis invalid')
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
    meta={'id':'industrial_gantry_crane','owner':OWNER,'label':'Guindaste pórtico industrial','sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),'materials':len({o.active_material.name for o in objects}),'bounds_z_up':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'sources':sources,'method':'geometria autoral local por script Mixar/bpy','scope':'composição visual estática sem física, animação, capacidade ou operação','visual_approval':False,'tangent_basis':{'before':before,'after':after,'corrected_accessors':fixed},'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('GANTRY_MODEL',json.dumps({k:meta[k] for k in ('sha256','meshes','triangles','materials','bounds_z_up')},ensure_ascii=False))


if __name__=='__main__':main()
