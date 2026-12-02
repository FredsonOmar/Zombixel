"""Original static treatment-room cutaway; local Mixar/bpy, no external service.
No clinical functioning or architectural certification is implied.
"""
from pathlib import Path
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'assets/environment_3d/hospital_treatment_room'
MODEL=FOLDER/'hospital_treatment_room.glb'
OWNER='hospital-entrance-and-nursing-sequence'


def main():
    import bpy
    from mathutils import Vector
    claim=json.loads((FOLDER/'production-claim.json').read_text(encoding='utf-8'))
    if claim['owner']!=OWNER or claim['id']!='hospital_treatment_room':
        raise ValueError('Production namespace belongs to another owner')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    records={r['asset_id']:r for r in provenance['assets']}
    sources={}

    def material(name,color,roughness=.7,metal=0,source=None):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        m.diffuse_color=(*color,1)
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*color,1)
        bs.inputs['Roughness'].default_value=roughness
        bs.inputs['Metallic'].default_value=metal
        if source:
            for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
                rec=records[source]['maps'][role]
                path=ROOT/rec['path']
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                if digest!=rec['sha256']:
                    raise ValueError('Material source drift: '+str(path))
                sources[rec['path']]={'path':rec['path'],'sha256':digest,'role':role,'license':'CC0-1.0 per project Poly Haven provenance'}
                tex=m.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image=bpy.data.images.load(str(path),check_existing=True)
                tex.image.colorspace_settings.name=space
                if slot:
                    m.node_tree.links.new(tex.outputs['Color'],bs.inputs[slot])
                else:
                    normal=m.node_tree.nodes.new('ShaderNodeNormalMap')
                    normal.inputs['Strength'].default_value=.28
                    m.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color'])
                    m.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
        return m

    floor=material('Concrete floor PBR',(1,1,1),source='concrete_floor_worn_001')
    plaster=material('Mineral plaster PBR',(1,1,1),source='white_plaster_02')
    steel=material('Satin stainless steel',(.32,.36,.37),.38,.72)
    enamel=material('Clinical warm white enamel',(.62,.65,.61),.66)
    teal=material('Muted blue green panel',(.13,.25,.27),.68)
    rubber=material('Rubber and bumpers',(.025,.031,.033),.88)
    fabric=material('Opaque woven screen',(.30,.43,.42),.97)
    bs=fabric.node_tree.nodes.get('Principled BSDF')
    # Restrained cloth surface, geometry supplies the visible folds.
    bs.inputs['Sheen Weight'].default_value=.18

    def box(name,location,size,mat,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=location)
        o=bpy.context.object
        o.name=name
        o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(mat)
        if bevel:
            mod=o.modifiers.new('Small edge radius','BEVEL')
            mod.width=min(bevel,min(size)*.35)
            mod.segments=3
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return o

    def rod(name,a,b,r,mat,sides=16):
        v=Vector(b)-Vector(a)
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2)
        o=bpy.context.object
        o.name=name
        o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
        o.data.materials.append(mat)
        return o

    def caster(prefix,x,y,angle=0,r=.065):
        axle=Vector((math.cos(angle),math.sin(angle),0))
        z=r
        center=Vector((x,y,z))
        rod(prefix+' tire',center-axle*.021,center+axle*.021,r,rubber,20)
        rod(prefix+' axle',center-axle*.036,center+axle*.036,r*.34,steel,16)
        for sign in (-1,1):
            p=center+axle*sign*.030
            rod(prefix+' fork',p,(p.x,p.y,.175),.010,steel,12)
        rod(prefix+' pivot',(x,y,.15),(x,y,.22),.017,steel,16)

    # Shell boundaries meet without coplanar overlap. Front and right are open.
    box('Room floor',(0,0,-.10),(5.4,4.6,.20),floor)
    box('Back wall',(.075,2.225,1.4),(5.25,.15,2.8),plaster)
    box('Left wall',(-2.625,0,1.4),(.15,4.6,2.8),plaster)
    box('Back skirting',(.075,2.141,.07),(5.20,.018,.14),teal)
    box('Left skirting',(-2.541,-.075,.07),(.018,4.43,.14),teal)
    box('Left wall protection',(-2.515,-.15,.92),(.045,4.1,.12),enamel,.008)
    box('Back wall protection',(.075,2.115,.92),(5.13,.045,.12),enamel,.008)

    # Medical trolley: four casters, closed drawers and a genuinely open lower tray.
    cx,cy=-1.30,.15
    for dx in (-.35,.35):
        for dy in (-.24,.24):
            caster('Cart caster',cx+dx,cy+dy,0 if dy<0 else .25)
            rod('Cart upright',(cx+dx,cy+dy,.215),(cx+dx,cy+dy,.98),.022,steel)
    box('Cart lower tray',(cx,cy,.265),(.76,.55,.035),steel,.005)
    for dx in (-.36,.36):
        box('Cart lower tray side',(cx+dx,cy,.31),(.035,.55,.065),steel,.005)
    box('Cart lower tray back',(cx,cy+.26,.31),(.69,.03,.065),steel,.004)
    box('Cart cabinet body',(cx,cy,.655),(.67,.47,.46),enamel,.018)
    for z in (.51,.655,.80):
        box('Cart drawer front',(cx,cy-.25,z),(.635,.035,.128),teal,.008)
        rod('Cart drawer handle',(cx-.13,cy-.288,z),(cx+.13,cy-.288,z),.010,steel)
    box('Cart top tray',(cx,cy,.935),(.84,.63,.045),steel,.009)
    for dx in (-.40,.40):
        box('Cart top tray rim',(cx+dx,cy,.99),(.025,.63,.08),steel,.005)
    box('Cart top tray back rim',(cx,cy+.30,.99),(.775,.025,.08),steel,.005)
    for dy in (-.22,.22):
        rod('Cart handle bracket',(cx-.35,cy+dy,.85),(cx-.52,cy+dy,.85),.014,steel)
        rod('Cart handle rise',(cx-.52,cy+dy,.85),(cx-.52,cy+dy,1.02),.014,steel)
    rod('Cart push handle',(cx-.52,cy-.22,1.02),(cx-.52,cy+.22,1.02),.021,rubber)
    for dx in (-.41,.41):
        for dy in (-.30,.30):
            box('Cart bumper',(cx+dx,cy+dy,.92),(.055,.055,.08),rubber,.015)

    # Auxiliary table: a distinct lighter open structure with two supported trays.
    tx,ty=1.28,-.75
    for dx in (-.36,.36):
        for dy in (-.23,.23):
            caster('Table caster',tx+dx,ty+dy,.1 if dx>0 else -.15)
            rod('Table leg',(tx+dx,ty+dy,.215),(tx+dx,ty+dy,.855),.018,steel)
    for z,label in ((.30,'lower'),(.85,'upper')):
        box('Table '+label+' tray',(tx,ty,z),(.79,.54,.035),steel,.006)
        for dx in (-.38,.38):
            box('Table '+label+' side lip',(tx+dx,ty,z+.045),(.025,.54,.055),steel,.004)
        box('Table '+label+' back lip',(tx,ty+.257,z+.045),(.735,.025,.055),steel,.004)
    for dy in (-.23,.23):
        rod('Table carrying handle',(tx-.36,ty+dy,.89),(tx+.36,ty+dy,.89),.012,steel)

    # Empty IV stand: cosmetics only, no bag, fluid line or functional controls.
    sx,sy=-.05,1.10
    rod('Stand central base',(sx,sy,.12),(sx,sy,.25),.072,steel,24)
    for i in range(5):
        a=2*math.pi*i/5
        ex,ey=sx+.38*math.cos(a),sy+.38*math.sin(a)
        caster('Stand caster',ex,ey,a+.5,r=.05)
        rod('Stand radial foot',(sx,sy,.18),(ex,ey,.18),.019,steel)
    rod('Stand lower mast',(sx,sy,.20),(sx,sy,1.40),.023,steel,24)
    rod('Stand extension',(sx,sy,1.36),(sx,sy,2.09),.014,steel,20)
    rod('Stand collar',(sx,sy,1.33),(sx,sy,1.41),.034,rubber)
    rod('Stand adjustment knob',(sx+.02,sy,1.37),(sx+.065,sy,1.37),.021,rubber)
    for sign in (-1,1):
        rod('Stand crossbar',(sx,sy,2.07),(sx+sign*.25,sy,2.07),.011,steel)
        # Hook bent upward at each end, intentionally empty.
        arc=[]
        for j in range(9):
            a=-math.pi/2+j*math.pi/8
            arc.append((sx+sign*(.25+.045*math.cos(a)),sy,2.115+.045*math.sin(a)))
        for p,q in zip(arc,arc[1:]):
            rod('Stand empty hook',p,q,.009,steel,12)

    # Folding screen: three real panels in a shallow zigzag, opaque textile.
    # Each panel remains its own frame; no duplicate bed or examination couch.
    start=Vector((.30,1.62,0))
    panel_width=.72
    for index,angle in enumerate((math.radians(-12),math.radians(17),math.radians(-12))):
        direction=Vector((math.cos(angle),math.sin(angle),0))
        normal=Vector((-math.sin(angle),math.cos(angle),0))
        end=start+direction*panel_width
        for p in (start,end):
            rod('Screen upright',(p.x,p.y,.20),(p.x,p.y,1.88),.015,steel)
        for z in (.36,1.88):
            rod('Screen horizontal frame',(start.x,start.y,z),(end.x,end.y,z),.015,steel)
        for frac in (.18,.82):
            p=start+direction*(panel_width*frac)
            # Two transverse feet support each independent frame segment.
            rod('Screen foot stem',(p.x,p.y,.10),(p.x,p.y,.37),.014,steel)
            rod('Screen transverse foot',p-normal*.17+Vector((0,0,.10)),p+normal*.17+Vector((0,0,.10)),.018,steel)
            for sign in (-1,1):
                foot=p+normal*sign*.17
                caster('Screen caster',foot.x,foot.y,angle,r=.05)
        # Closed wavy fabric sheet, thickness .012; small shallow folds.
        verts=[]
        count=24
        for side in (-1,1):
            for z in (.43,1.80):
                for j in range(count+1):
                    u=.035+(panel_width-.07)*j/count
                    offset=.014*math.sin(j/count*math.tau*5)+side*.006
                    p=start+direction*u+normal*offset
                    verts.append((p.x,p.y,z))
        row=count+1
        faces=[]
        for j in range(count):
            faces.append((j,j+1,row+j+1,row+j))
            faces.append((2*row+j,3*row+j,3*row+j+1,2*row+j+1))
            faces.append((j,2*row+j,2*row+j+1,j+1))
            faces.append((row+j,row+j+1,3*row+j+1,3*row+j))
        faces.extend([(0,row,3*row,2*row),(count,2*row+count,3*row+count,row+count)])
        data=bpy.data.meshes.new('Folded fabric geometry')
        data.from_pydata(verts,[],faces)
        data.update()
        obj=bpy.data.objects.new('Screen textile panel '+str(index),data)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(fabric)
        for j in range(7):
            p=start+direction*(.055+j*(panel_width-.11)/6)
            rod('Screen cloth hanger',(p.x,p.y,1.79),(p.x,p.y,1.88),.006,steel,12)
        if index:
            for z in (.55,1.65):
                rod('Screen hinge',(start.x,start.y,z-.045),(start.x,start.y,z+.045),.024,steel,16)
        start=end

    # UVs follow actual triangulated world-space geometry, not a cube smart unwrap.
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for obj in meshes:
        bpy.context.view_layer.objects.active=obj
        tri=obj.modifiers.new('Export triangles','TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=tri.name)
        uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name='UVMap')
        tile=2 if obj.active_material==floor else 1.5
        for poly in obj.data.polygons:
            n=(obj.matrix_world.to_3x3()@poly.normal).normalized()
            axis=max(range(3),key=lambda k:abs(n[k]))
            for li in poly.loop_indices:
                p=obj.matrix_world@obj.data.vertices[obj.data.loops[li].vertex_index].co
                uv.data[li].uv=(p.x/tile,p.y/tile) if axis==2 else ((p.x/tile,p.z/tile) if axis==1 else (p.y/tile,p.z/tile))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(MODEL),export_format='GLB',export_yup=True,export_apply=True,export_tangents=True)
    points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    dimensions=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    meta={'id':'hospital_treatment_room','label':'Sala de tratamento','owner':OWNER,'method':'Original local Mixar/bpy script geometry; no external generation','scope':'Static cutaway; no patient, clinical function, gameplay or physics','sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'meshes':len(meshes),'triangles':sum(len(o.data.polygons) for o in meshes),'dimensions_m_artistic_mixar_xyz':dimensions,'sources':list(sources.values()),'components':['Room floor','Cart cabinet body','Cart top tray','Table upper tray','Stand lower mast','Screen textile panel 0','Screen textile panel 1','Screen textile panel 2']}
    MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('TREATMENT_MODEL',json.dumps({k:v for k,v in meta.items() if k!='sources'},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
