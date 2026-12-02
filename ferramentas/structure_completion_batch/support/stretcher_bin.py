"""Original static clinical props. Run with Mixar -b --factory-startup --python-exit-code 5 --python this_file."""
from pathlib import Path
import math, json, hashlib, os, sys, struct

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
DEST=ROOT/'assets/environment_3d/structure_completion_batch/support'
OUT=Path(os.environ.get('STRETCHER_RENDER_DIR',str(ROOT/'output/structure-completion-support-stretcher-bin')))
claim=json.loads((ROOT/'ferramentas/structure_completion_batch/ownership.json').read_text(encoding='utf8'))
assert claim['owner']=='hospital-entrance-nursing-treatment-sequence'
DEST.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)

def mat(name,color,metal=0,rough=.5):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    return m
steel=mat('Satin steel',(.35,.40,.40),.7,.4)
enamel=mat('Warm enamel',(.68,.72,.70),.12,.48)
rubber=mat('Dark rubber',(.025,.032,.034),0,.8)
vinyl=mat('Blue green vinyl',(.095,.23,.25),0,.65)

# A subtle generic micro-surface proxy, not a claim that concrete is vinyl or rubber.
# The clean steel and enamel remain analytical: the source library has no clean metal scan.
provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
source=next(a for a in provenance['assets'] if a['asset_id']=='concrete_floor_worn_001')
def source_image(role):
    entry=source['maps'][role]; path=ROOT/entry['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'], path
    img=bpy.data.images.load(str(path),check_existing=True); img.colorspace_settings.name='Non-Color'
    return img
normal_image=source_image('normal_opengl'); rough_image=source_image('roughness')
for material in (rubber,vinyl):
    nodes=material.node_tree.nodes; links=material.node_tree.links; p=nodes.get('Principled BSDF')
    tex=nodes.new('ShaderNodeTexImage'); tex.image=normal_image
    nm=nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.12
    links.new(tex.outputs['Color'],nm.inputs['Color']); links.new(nm.outputs['Normal'],p.inputs['Normal'])
    tex=nodes.new('ShaderNodeTexImage'); tex.image=rough_image
    links.new(tex.outputs['Color'],p.inputs['Roughness'])

def box(name,p,s,m,b=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p); o=bpy.context.object; o.name=name; o.dimensions=s
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
    if b:
        mod=o.modifiers.new('edge','BEVEL'); mod.width=min(b,min(s)*.2); mod.segments=2; bpy.ops.object.modifier_apply(modifier=mod.name)
    return o

def rod(name,a,b,r,m,n=16):
    a,b=Vector(a),Vector(b); v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=v.length,location=(a+b)*.5)
    o=bpy.context.object; o.name=name; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(m); return o

def caster(i,x,y):
    z=.075
    rod('Wheel tire '+str(i),(x,y-.024,z),(x,y+.024,z),.075,rubber,24)
    rod('Wheel hub '+str(i),(x,y-.035,z),(x,y+.035,z),.025,steel)
    for s in (-1,1): rod('Wheel fork '+str(i)+' '+str(s),(x,y+s*.034,z),(x,y+s*.034,.205),.010,steel)
    rod('Swivel '+str(i),(x,y,.19),(x,y,.27),.020,steel)

def stretcher():
    for i,(x,y) in enumerate(( (x,y) for x in (-.83,.83) for y in (-.32,.32))):
        caster(i,x,y); rod('Leg '+str(i),(x,y,.25),(x,y,.79),.025,steel)
    for y in (-.32,.32):
        rod('Lower longitudinal rail',(-.83,y,.26),(.83,y,.26),.023,steel)
        rod('Upper longitudinal rail',(-.94,y,.76),(.94,y,.76),.025,steel)
    for x in (-.83,.83): rod('Lower cross rail',(x,-.32,.26),(x,.32,.26),.023,steel)
    box('Platform',(0,0,.785),(1.93,.70,.075),enamel,.012)
    box('Mattress',(0,0,.865),(1.85,.64,.13),vinyl,.045)
    box('Head cushion',(-.62,0,.946),(.40,.56,.035),enamel,.014)
    for side in (-1,1):
        y=side*.365
        for x in (-.57,.57): rod('Guard upright',(x,y,.76),(x,y,1.15),.018,steel)
        rod('Guard top',(-.57,y,1.15),(.57,y,1.15),.020,steel)
        rod('Guard middle',(-.57,y,1.00),(.57,y,1.00),.014,steel)
    for y in (-.27,.27): rod('Push handle bracket',(-.91,y,.77),(-1.08,y,.92),.018,steel)
    rod('Push grip',(-1.08,-.27,.92),(-1.08,.27,.92),.022,rubber)

def bin_model():
    box('Bin body',(0,0,.34),(.35,.29,.62),enamel,.025)
    box('Bin base',(0,0,.035),(.37,.31,.07),rubber,.012)
    box('Bin lid',(0,0,.67),(.39,.33,.055),steel,.014)
    rod('Lid hinge',(-.13,.165,.65),(.13,.165,.65),.018,steel)
    box('Pedal', (0,-.22,.055),(.16,.17,.028),rubber,.005)
    rod('Pedal linkage',(0,-.135,.09),(0,-.22,.055),.012,steel)
    rod('Rear operating rod',(.135,.155,.08),(.135,.155,.64),.010,steel)

def correct_exported_tangents(path):
    # Decide per accessor from actual triangle UV derivatives, not application version.
    raw=bytearray(path.read_bytes()); jl=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+jl]); base=28+jl
    def values(i):
        a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]
        assert not a.get('sparse')
        fmt={5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']]
        count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        size=struct.calcsize('<'+fmt*count); start=base+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',size)
        return [struct.unpack_from('<'+fmt*count,raw,start+j*stride) for j in range(a['count'])]
    evidence={}
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            at=prim['attributes']; pos=values(at['POSITION']); uv=values(at['TEXCOORD_0']); ns=values(at['NORMAL']); ts=values(at['TANGENT']); ix=[x[0] for x in values(prim['indices'])]
            signs=evidence.setdefault(at['TANGENT'],set())
            for j in range(0,len(ix),3):
                x,y,z=ix[j:j+3]; e1=Vector(pos[y])-Vector(pos[x]); e2=Vector(pos[z])-Vector(pos[x]); d1=Vector(uv[y])-Vector(uv[x]); d2=Vector(uv[z])-Vector(uv[x]); det=d1.x*d2.y-d1.y*d2.x
                assert abs(det)>1e-12, 'degenerate UV triangle'
                t=(e1*d2.y-e2*d1.y)/det; b=(e2*d1.x-e1*d2.x)/det
                for q in (x,y,z):
                    n=Vector(ns[q]); tangent=Vector(ts[q][:3]); projected=t-n*n.dot(t)
                    assert projected.length>1e-12 and b.length>1e-12
                    assert projected.normalized().dot(tangent)>.99
                    bitangent=b-n*n.dot(b)-tangent*tangent.dot(b)
                    assert bitangent.length>1e-12
                    hand=n.cross(tangent).dot(bitangent.normalized())*ts[q][3]
                    assert abs(hand)>.99
                    signs.add(1 if hand>0 else -1)
    fixed=0
    for i,signs in evidence.items():
        assert len(signs)==1, 'mixed tangent handedness in accessor'
        if signs=={-1}:
            a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]
            assert a['componentType']==5126 and a['type']=='VEC4'
            start=base+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',16)
            for j in range(a['count']):
                off=start+j*stride+12; struct.pack_into('<f',raw,off,-struct.unpack_from('<f',raw,off)[0])
            fixed+=1
    path.write_bytes(raw); print('UV derivative tangent accessors corrected',fixed,flush=True)

def finalize(identifier):
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for o in objects:
        bpy.context.view_layer.objects.active=o
        tri=o.modifiers.new('triangles','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for f in o.data.polygons:
            normal=(o.matrix_world.to_3x3()@f.normal).normalized(); axis=max(range(3),key=lambda k:abs(normal[k]))
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT')
    path=DEST/(identifier+'_intact.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_tangents=True)
    correct_exported_tangents(path)
    print('EXPORT',identifier,len(objects),sum(len(o.data.polygons) for o in objects),hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    if os.environ.get('SUPPORT_SKIP_RENDER')=='1': return
    # Render the actual imported GLB; no ground geometry is exported.
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)])
    center=(lo+hi)*.5; span=max(hi-lo)
    bpy.ops.object.camera_add(location=center+Vector((1.8,-2.6,1.8))*span)
    cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=span*1.65; bpy.context.scene.camera=cam
    bpy.ops.object.light_add(type='AREA',location=center+Vector((0,-2,3))*span); lamp=bpy.context.object; lamp.data.energy=500*span*span; lamp.data.shape='DISK'; lamp.data.size=4*span
    lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
    scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=24
    scene.world.color=(.32,.32,.32); scene.render.resolution_x=1000; scene.render.resolution_y=800; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(OUT/(identifier+'_intact.png')); bpy.ops.render.render(write_still=True)
    print('BOUNDS',identifier,list(lo),list(hi),flush=True)

if __name__=='__main__':
    for name,fn in [('patient_transport_stretcher',stretcher),('clinical_bin',bin_model)]:
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
        fn(); finalize(name)
