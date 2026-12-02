"""Original static laundry cutaway; run in Mixar background, no import side effects."""
from pathlib import Path
import hashlib,json,math,struct

def correct_exported_tangent_handedness(path):
    """Correct this Mixar export's independently verified reversed tangent W.

    Keep all other GLB bytes intact; reject unexpected accessor layouts instead
    of applying a blind offset. The independent post-export audit is mandatory.
    """
    data=bytearray(path.read_bytes())
    magic,version,total=struct.unpack_from('<4sII',data,0)
    assert (magic,version,total)==(b'glTF',2,len(data))
    json_len,json_type=struct.unpack_from('<I4s',data,12);assert json_type==b'JSON'
    doc=json.loads(data[20:20+json_len]);header=20+json_len
    bin_len,bin_type=struct.unpack_from('<I4s',data,header);assert bin_type==b'BIN\x00' and header+8+bin_len==len(data)
    base=header+8; accessor_ids={p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}
    assert accessor_ids
    count=0
    for index in accessor_ids:
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and a['type']=='VEC4' and 'sparse' not in a and v.get('buffer',0)==0
        stride=v.get('byteStride',16);offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        assert stride>=16 and offset>=v.get('byteOffset',0) and offset+(a['count']-1)*stride+16<=v.get('byteOffset',0)+v['byteLength']<=bin_len
        for i in range(a['count']):
            pos=base+offset+i*stride+12;w=struct.unpack_from('<f',data,pos)[0];assert w in (-1.0,1.0)
            struct.pack_into('<f',data,pos,-w);count+=1
    assert count
    path.write_bytes(data)
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/hospital_laundry/hospital_laundry.glb'
TOKEN='77628fadaabe41f59f6d4f369b543262'
def guard():
    owner=json.loads((ROOT/'ferramentas/hospital_laundry/ownership.json').read_text(encoding='utf8'))
    assert owner['owner']=='urban-street-patient-room-sequence' and owner['token']==TOKEN

def main():
    import bpy
    from mathutils import Vector
    guard();OUT.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    records={v['asset_id']:v for v in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[];groups={};group='Architecture'
    def material(name,color,rough=.75,metal=0,source=None):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
        if source:
            for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
                rec=records[source]['maps'][role];path=ROOT/rec['path'];digest=hashlib.sha256(path.read_bytes()).hexdigest();assert digest==rec['sha256'];sources.append({'asset_id':source,'role':role,**rec,'license':'CC0-1.0 Poly Haven; see assets/residential_quality/PROVENANCE.json'})
                tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True)
                if role!='diffuse':tex.image.colorspace_settings.name='Non-Color'
                if slot:m.node_tree.links.new(tex.outputs['Color'],p.inputs[slot])
                else:
                    n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.18;m.node_tree.links.new(tex.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
        return m
    wall=material('Mineral plaster',(.7,.7,.7),source='white_plaster_02');floor=material('Mineral floor',(.7,.7,.7),source='concrete_floor_worn_001')
    paint=material('Soft grey enamel',(.49,.55,.54),.46,.25);steel=material('Satin steel',(.32,.37,.38),.37,.72);dark=material('Dark rubber',(.025,.034,.036),.85);glass=material('Dark glass',(.055,.11,.12),.23,.3);linen=material('Ivory linen',(.72,.71,.65),.93);blue=material('Grey blue linen',(.28,.38,.40),.95);trim=material('Wall guard',(.28,.37,.35),.7)
    def tag(o):
        if group not in groups:
            root=bpy.data.objects.new(group,None);bpy.context.collection.objects.link(root);groups[group]=root
        o.parent=groups[group];return o
    def box(name,loc,size,mat,bev=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        if bev:
            mod=o.modifiers.new('Edge radii','BEVEL');mod.width=min(bev,min(size)*.42);mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name)
        return tag(o)
    def cyl(name,loc,r,depth,mat,rot=(0,0,0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,location=loc,rotation=rot);o=bpy.context.object;o.name=name;o.data.materials.append(mat);return tag(o)
    def beam(name,a,b,r,mat):
        a,b=Vector(a),Vector(b);o=cyl(name,(a+b)/2,r,(b-a).length,mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
    def torus(name,loc,major,minor,mat):
        bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=12,location=loc,rotation=(math.pi/2,0,0),major_radius=major,minor_radius=minor);o=bpy.context.object;o.name=name;o.data.materials.append(mat);return tag(o)
    box('Floor',(0,0,-.10),(5.6,4.4,.20),floor);box('Back wall',(0,2.11,1.45),(5.6,.18,2.9),wall);box('Left return',(-2.71,-.045,1.45),(.18,4.13,2.9),wall)
    box('Rear baseboard',(0,2.005,.09),(5.4,.035,.18),trim);box('Left baseboard',(-2.605,0,.09),(.035,4,.18),trim)
    # Solid shell behind a genuinely perforated front panel; depth is in source Y.
    glass.diffuse_color=(.12,.22,.23,.10)
    gp=glass.node_tree.nodes.get('Principled BSDF');gp.inputs['Base Color'].default_value=(.12,.22,.23,1);gp.inputs['Alpha'].default_value=.10
    glass.surface_render_method='DITHERED'
    def aperture_panel(x):
        angles=sorted([2*math.pi*j/64 for j in range(64)]+[math.atan2(dz*.66,dx*.55)%(2*math.pi) for dx in (-1,1) for dz in (-1,1)])
        verts=[]; faces=[]; n=len(angles); radius=.37
        for y in (.775,.81):
            for a in angles:
                dx=math.cos(a); dz=math.sin(a)
                # Ray intersects rectangular fascia boundary, enclosing the circular hole.
                k=min(.55/abs(dx) if abs(dx)>1e-9 else 1e9,.66/abs(dz) if abs(dz)>1e-9 else 1e9)
                verts.extend([(x+radius*dx,y,.77+radius*dz),(x+k*dx,y,.77+k*dz)])
        for j in range(n):
            q=(j+1)%n; a=2*j;b=2*q; c=2*n+a;d=2*n+b
            faces.extend([(a,b,b+1,a+1),(c+1,d+1,d,c),(a,c,d,b),(a+1,b+1,d+1,c+1)])
        # The generated quads above wind inward; orient the closed fascia outwards.
        faces=[tuple(reversed(face)) for face in faces]
        mesh=bpy.data.meshes.new('Perforated fascia mesh');mesh.from_pydata(verts,[],faces);mesh.update()
        obj=bpy.data.objects.new('Perforated washer fascia',mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(paint);tag(obj)
    def drum(x):
        n=64;verts=[];faces=[]
        for y,r in ((.81,.37),(1.10,.31)):
            for j in range(n):
                a=2*math.pi*j/n;verts.append((x+r*math.cos(a),y,.77+r*math.sin(a)))
        for j in range(n):q=(j+1)%n;faces.append((j,q,n+q,n+j))
        mesh=bpy.data.meshes.new('Cavity liner mesh');mesh.from_pydata(verts,[],faces);mesh.update();obj=bpy.data.objects.new('Recessed drum liner',mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(dark);tag(obj)
    # Two distinct machines with front circular rims and recessed dark glazing.
    for i,x in enumerate((-.86,.42),1):
        group='Washer_%02d'%i
        for dx in (-.43,.43):
            for dy in (-.38,.38):box('Machine foot',(x+dx,1.29+dy,.055),(.12,.12,.11),dark,.012)
        box('Enamel washer housing',(x,1.455,.77),(1.10,.70,1.32),paint,.035)
        for dx in (-.48,.48):box('Shell side',(x+dx,.955,.77),(.14,.29,1.32),paint,.01)
        # End crosspieces at the side rails to eliminate coplanar corner
        # overlaps implicated in the black rectangles.
        for z in (.18,1.36):box('Shell crosspiece',(x,.955,z),(.82,.29,.14),paint,.01)
        aperture_panel(x);drum(x)
        cyl('Dark cavity back',(x,1.105,.77),.31,.012,dark,(math.pi/2,0,0))
        torus('Drum inner rim',(x,1.075,.77),.265,.014,steel)
        for dz in (-.12,.12):box('Drum internal rib',(x,1.085,.77+dz),(.32,.018,.025),steel,.008)
        box('Upper fascia',(x,.759,1.27),(.98,.028,.16),steel,.012)
        cyl('Unlabelled selector knob',(x-.29,.729,1.27),.055,.045,dark,(math.pi/2,0,0))
        for dx in (.12,.23,.34):cyl('Unlabelled push button',(x+dx,.731,1.27),.023,.038,dark,(math.pi/2,0,0))
        cyl('Recessed dark door glazing',(x,.751,.77),.35,.012,glass,(math.pi/2,0,0))
        torus('Rubber door gasket',(x,.716,.77),.379,.035,dark)
        torus('Steel door bezel',(x,.691,.77),.423,.041,steel)
        box('Door handle',(x+.38,.635,.77),(.065,.08,.18),steel,.02)
    group='Sorting_table';tx,ty=-1.65,-.55
    for dx in (-.61,.61):
        for dy in (-.30,.30):box('Table leg',(tx+dx,ty+dy,.43),(.065,.065,.86),steel,.008)
    box('Lower shelf',(tx,ty,.24),(1.24,.62,.045),steel,.01);box('Sorting surface',(tx,ty,.88),(1.38,.76,.065),steel,.016)
    group='Folded_linen'
    for x,mat in ((-1.98,linen),(-1.35,blue)):
        for j in range(3):box('Folded textile',(x,ty,.9475+j*.07),(.50,.43,.07),mat,.028)
    group='Wire_cart';cx,cy=1.52,-.76
    # Four wheels touch floor; wire cage has actual openings, no solid walls.
    for dx in (-.42,.42):
        for dy in (-.27,.27):
            cyl('Cart caster',(cx+dx,cy+dy,.085),.085,.075,dark,(0,math.pi/2,0));beam('Caster stem',(cx+dx,cy+dy,.16),(cx+dx,cy+dy,.25),.025,steel)
    for z in (.25,.93):
        for yy in (cy-.32,cy+.32):beam('Basket horizontal long',(cx-.47,yy,z),(cx+.47,yy,z),.018,steel)
        for xx in (cx-.47,cx+.47):beam('Basket horizontal end',(xx,cy-.32,z),(xx,cy+.32,z),.018,steel)
    for xx in (cx-.47,cx+.47):
        for yy in (cy-.32,cy+.32):beam('Basket corner',(xx,yy,.25),(xx,yy,.93),.018,steel)
    for i in range(1,6):
        x=cx-.47+i*.94/6
        for y in (cy-.32,cy+.32):beam('Basket wire',(x,y,.25),(x,y,.93),.009,steel)
    for x in (cx-.47,cx+.47):
        for i in range(1,4):
            y=cy-.32+i*.64/4;beam('Basket end wire',(x,y,.25),(x,y,.93),.009,steel)
    for i in range(1,5):
        x=cx-.47+i*.94/5;beam('Basket base wire',(x,cy-.32,.25),(x,cy+.32,.25),.009,steel)
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        bpy.context.view_layer.objects.active=o;o.select_set(True);mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
        # Smart projection ensures non-degenerate per-face UVs for toruses, beams and bevels.
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.005);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
    guard();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    correct_exported_tangent_handedness(OUT)
    bpy.context.view_layer.update();pts=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box];bounds=[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]
    meta={'label':'Lavanderia hospitalar de serviço','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(len(o.data.polygons) for o in objects),'bounds_source_xyz':bounds,'groups':list(groups),'sources':sources,'method':'Original local Mixar/bpy script-authored geometry, not GUI modeling','units':'metres; artistic proposal','scope':'Static cutaway; no branding, gameplay, collisions, LOD, interiors or mechanical simulation','design_checks':{'floor_top':0,'cart_casters':4,'cart_caster_bottom':0,'machine_feet_bottom':0,'table_feet_bottom':0,'table_top':.9125,'linen_bottom':.9125,'door_glazing_y':.751,'door_bezel_y':.691}}
    guard();OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('LAUNDRY_META',json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
