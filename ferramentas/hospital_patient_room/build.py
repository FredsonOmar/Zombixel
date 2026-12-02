"""Original patient-room cutaway, authored locally with Mixar/bpy. No import effects."""
from pathlib import Path
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/hospital_patient_room/hospital_patient_room.glb'

def main():
    import bpy
    from mathutils import Vector
    OUT.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    records={v['asset_id']:v for v in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}
    sources={}
    groups={}
    current_group='Architecture'
    def material(name,color,rough=.75,metal=0,source=None,alpha=1):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,alpha);m.use_nodes=True
        nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*color,alpha);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Alpha'].default_value=alpha
        if alpha<1:m.surface_render_method='DITHERED'
        if source:
            for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
                rec=records[source]['maps'][role];path=ROOT/rec['path'];digest=hashlib.sha256(path.read_bytes()).hexdigest()
                assert digest==rec['sha256'],path
                sources[rec['path']]={**rec,'role':role,'license':'CC0-1.0; Poly Haven; project source record'}
                tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True)
                if role!='diffuse':tex.image.colorspace_settings.name='Non-Color'
                if slot:links.new(tex.outputs['Color'],p.inputs[slot])
                else:
                    normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.22
                    links.new(tex.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],p.inputs['Normal'])
        return m
    plaster=material('Reboco mineral',(.7,.7,.7),source='white_plaster_02')
    floor=material('Piso concreto claro',(.7,.7,.7),source='concrete_floor_worn_001')
    sage=material('Protecao verde acinzentada',(.28,.35,.32))
    paint=material('Aco esmaltado marfim',(.68,.72,.70),.48,.18)
    steel=material('Metal acetinado',(.22,.26,.27),.38,.75)
    rubber=material('Borracha escura',(.026,.031,.032),.9)
    linen=material('Lencol algodao',(.76,.77,.71),.97)
    blanket=material('Manta azul cinza',(.26,.37,.40),.96)
    curtain=material('Cortina tecido mineral',(.40,.52,.50),.98)
    glass=material('Vidro leve',(.40,.56,.60),.18,alpha=.27)
    def tag(o):
        if current_group not in groups:
            root=bpy.data.objects.new(current_group,None);bpy.context.collection.objects.link(root);groups[current_group]=root
        o.parent=groups[current_group]
        return o
    def box(name,loc,size,mat,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        if bevel:
            mod=o.modifiers.new('Rounded edge','BEVEL');mod.width=min(bevel,min(size)*.42);mod.segments=3
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return tag(o)
    def cylinder(name,loc,r,length,mat,rotation=(0,0,0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=r,depth=length,location=loc,rotation=rotation)
        o=bpy.context.object;o.name=name;o.data.materials.append(mat);return tag(o)
    def beam(name,a,b,r,mat):
        a,b=Vector(a),Vector(b);o=cylinder(name,(a+b)/2,r,(b-a).length,mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
    def pipe(name,points,r,mat):
        curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.bevel_depth=r;curve.bevel_resolution=2;curve.resolution_u=1;curve.use_fill_caps=True
        spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
        for dst,src in zip(spline.points,points):dst.co=(*src,1)
        o=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(o);o.data.materials.append(mat)
        bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o=bpy.context.object;return tag(o)
    # A 6 x 5 m cutaway. Front and right are intentionally absent, not broken walls.
    box('Floor slab',(0,0,-.10),(6,5,.20),floor)
    box('Left cutaway wall',(-2.91,0,1.5),(.18,5,3),plaster)
    # The rear window is an actual aperture: separate lower/top/side wall volumes.
    box('Rear lower wall',(.09,2.41,.60),(5.82,.18,1.20),plaster)
    box('Rear upper wall',(.09,2.41,2.70),(5.82,.18,.60),plaster)
    box('Rear left window pier',(-1.81,2.41,1.8),(2.02,.18,1.2),plaster)
    box('Rear right window pier',(2.4,2.41,1.8),(1.2,.18,1.2),plaster)
    for z,h in [(.10,.20),(.90,.18)]:
        box('Rear skirting' if z<.2 else 'Rear wall protection',(0,2.30,z),(5.82,.04,h),sage)
        box('Left skirting' if z<.2 else 'Left wall protection',(-2.80,0,z),(.04,4.82,h),sage)
    for x in (-.80,.50,1.80):box('Window upright',(x,2.39,1.80),(.055,.12,1.25),paint,.009)
    for z in (1.2,2.4):box('Window horizontal',(.50,2.39,z),(2.65,.12,.055),paint,.009)
    for x in (-.15,1.15):box('Window glass',(x,2.40,1.80),(1.22,.025,1.13),glass)
    box('Window sill',(.50,2.30,1.18),(2.79,.34,.07),paint,.014)
    # Bed frame: independent rails and clear openings, not a solid cage.
    current_group='PatientBed';cx,cy=-.65,.20
    for x in (cx-.49,cx+.49):box('Bed longitudinal rail',(x,cy,.50),(.075,2.18,.11),paint,.018)
    for y in (cy-.85,cy,cy+.85):box('Bed transverse brace',(cx,y,.50),(1.05,.07,.10),paint,.016)
    box('Bed deck',(cx,cy,.585),(1.03,2.15,.07),paint,.022)
    for x in (cx-.43,cx+.43):
        for y in (cy-.82,cy+.82):
            cylinder('Bed support',(x,y,.34),.043,.35,paint)
            box('Caster fork',(x,y,.14),(.11,.10,.18),steel,.013)
            cylinder('Rubber caster',(x,y,.075),.075,.065,rubber,(0,math.pi/2,0))
            cylinder('Caster hub',(x+.036,y,.075),.030,.012,steel,(0,math.pi/2,0))
    box('Mattress',(cx,cy,.72),(1.02,2.10,.20),linen,.075)
    box('Arranged sheet',(cx,cy,.826),(1.025,2.10,.025),linen,.01)
    box('Folded cover',(cx,cy-.35,.855),(1.04,1.25,.042),blanket,.016)
    box('Cover top fold',(cx,cy+.29,.869),(1.045,.12,.048),blanket,.014)
    box('Pillow',(cx,cy+.75,.92),(.75,.43,.15),linen,.065)
    for y,top in [(cy+1.13,1.32),(cy-1.13,1.15)]:
        pts=[(cx-.54,y,.53),(cx-.54,y,top-.10)]
        for i in range(1,7):
            a=math.pi-math.pi/2*i/6;pts.append((cx-.44+.10*math.cos(a),y,top-.10+.10*math.sin(a)))
        pts.append((cx+.44,y,top))
        for i in range(1,7):
            a=math.pi/2-math.pi/2*i/6;pts.append((cx+.44+.10*math.cos(a),y,top-.10+.10*math.sin(a)))
        pts.append((cx+.54,y,.53));pipe('Head hoop' if y>cy else 'Foot hoop',pts,.024,paint)
        box('Headboard inset' if y>cy else 'Footboard inset',(cx,y,top-.19),(.94,.045,.26),sage,.025)
    for x in (cx-.57,cx+.57):
        for z in (.94,1.20):beam('Side safety rail',(x,cy-.70,z),(x,cy+.66,z),.020,paint)
        for i in range(6):
            y=cy-.68+i*.265;beam('Side rail upright',(x,y,.94),(x,y,1.20),.016,paint)
        for y in (cy-.68,cy+.65):beam('Side rail support',(x,y,.57),(x,y,.96),.022,steel)
    # Bedside cabinet and visitor chair; all supports touch the floor.
    current_group='BedsideCabinet';tx,ty=-2.02,1.02
    box('Cabinet carcass',(tx,ty,.36),(.56,.49,.64),paint,.022)
    box('Cabinet top',(tx,ty,.703),(.60,.54,.045),sage,.014)
    for z in (.22,.45):
        box('Drawer front',(tx,ty-.253,z),(.50,.025,.19),paint,.01)
        beam('Drawer handle',(tx-.12,ty-.28,z+.02),(tx+.12,ty-.28,z+.02),.012,steel)
    for dx in (-.22,.22):
        for dy in (-.17,.17):box('Cabinet foot',(tx+dx,ty+dy,.035),(.045,.045,.07),rubber,.006)
    current_group='VisitorChair';qx,qy=2.05,-1.18
    for dx in (-.20,.20):
        for dy in (-.20,.20):beam('Chair leg',(qx+dx,qy+dy,0),(qx+dx,qy+dy,.45),.019,steel)
    box('Chair seat',(qx,qy,.47),(.48,.47,.07),sage,.029)
    for dx in (-.21,.21):beam('Chair back support',(qx+dx,qy+.19,.43),(qx+dx,qy+.24,.94),.018,steel)
    box('Chair back',(qx,qy+.24,.80),(.46,.07,.34),sage,.027)
    # A visibly supported track; curtain gathered at the rear, leaving the bed inspectable.
    current_group='PrivacyCurtain'
    box('Track post foot',(1.48,-1.45,.018),(.24,.24,.036),steel,.008)
    beam('Track front post',(1.48,-1.45,.035),(1.48,-1.45,2.62),.030,paint)
    beam('Curtain track',(1.48,-1.45,2.60),(1.48,2.33,2.60),.026,paint)
    box('Track wall bracket',(1.48,2.30,2.60),(.20,.06,.17),steel,.012)
    vertices=[];faces=[];n=96
    for i in range(n+1):
        t=i/n;y=.85+1.35*t;wave=math.cos(t*math.pi*16)
        x=1.48+.065*wave
        for z in (.25+.018*math.sin(t*math.pi*16),1.25,2.46):vertices.append((x,y,z))
    for i in range(n):
        for j in range(2):a=3*i+j;faces.append((a,a+3,a+4,a+1))
    mesh=bpy.data.meshes.new('Pleated fabric');mesh.from_pydata(vertices,[],faces);mesh.update()
    cloth=bpy.data.objects.new('Partially gathered privacy curtain',mesh);bpy.context.collection.objects.link(cloth);cloth.data.materials.append(curtain);tag(cloth)
    bpy.context.view_layer.objects.active=cloth;solid=cloth.modifiers.new('Fabric thickness','SOLIDIFY');solid.thickness=.008;bpy.ops.object.modifier_apply(modifier=solid.name)
    for i in range(9):
        y=.85+1.35*i/8;beam('Curtain hanger',(1.48+.065,y,2.46),(1.48,y,2.59),.009,steel)
    # Triangulate before world-scale UV projection to preserve a valid tangent basis.
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        tri=o.modifiers.new('Export triangulation','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]));tile=2 if o.active_material==floor else 1
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv=(p.x/tile,p.y/tile) if axis==2 else ((p.x/tile,p.z/tile) if axis==1 else (p.y/tile,p.z/tile))
        o.select_set(False)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    bpy.context.view_layer.update();pts=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    bounds=[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]
    metadata={'label':'Quarto hospitalar modular','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(len(o.data.polygons) for o in objects),'bounds_source_xyz':bounds,'groups':list(groups),'sources':list(sources.values()),'method':'Original local script-authored Mixar/bpy geometry; not GUI modeling','units':'metres; artistic proposal','scope':'Static cutaway room and furnishings; no patient, branding, collision, LOD, animation, gameplay or engine integration','variants':'One arranged bed, gathered curtain; no damaged/untidy states produced','checks_design':{'room_floor_top':0,'caster_count':4,'caster_bottom':0,'window_aperture_x':[-.8,1.8],'window_aperture_z':[1.2,2.4],'curtain_thickness':.008}}
    OUT.with_suffix('.asset.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PATIENT_ROOM_META',json.dumps(metadata,ensure_ascii=False))

if __name__=='__main__':main()
