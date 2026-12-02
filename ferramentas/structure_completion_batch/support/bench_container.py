"""Locally authored static props. Run: Mixar -b --factory-startup --python-exit-code 5 --python bench_container.py"""
from pathlib import Path
import hashlib, json, math, os
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
DEST=ROOT/'assets/environment_3d/structure_completion_batch/support'
OUT=ROOT/'output/structure-completion-batch/support/bench-container-renders'
assert json.loads((ROOT/'ferramentas/structure_completion_batch/ownership.json').read_text(encoding='utf8'))['owner']=='hospital-entrance-nursing-treatment-sequence'
DEST.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)

def material(name,c,metal=0,rough=.7):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*c,1)
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    return m
steel=material('Painted steel',(.24,.29,.28),.48,.48)
wood=material('Sealed wood',(.35,.22,.13),0,.72)
card=material('Unmarked medical cardboard',(.47,.39,.28),0,.88)
tape=material('Paper packing tape',(.65,.57,.42),0,.8)
plastic=material('Medical case shell',(.19,.33,.32),0,.56)
dark=material('Case gasket',(.025,.04,.04),0,.8)
light=material('Interior',(.48,.57,.53),0,.8)

def add_maps(mat, source, color=False, strength=.18):
    # Reuse hash-verified CC0 maps. Plaster microrelief is an approximation
    # for molded plastic/painted metal, not a claim of a plastic/metal scan.
    record=next(a for a in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets'] if a['asset_id']==source)
    nodes=mat.node_tree.nodes; links=mat.node_tree.links; shader=nodes.get('Principled BSDF')
    def image(role):
        entry=record['maps'][role]; path=ROOT/entry['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'], str(path)
        img=bpy.data.images.load(str(path),check_existing=True)
        img.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
        tex=nodes.new('ShaderNodeTexImage'); tex.image=img
        return tex
    if color: links.new(image('diffuse').outputs['Color'],shader.inputs['Base Color'])
    links.new(image('roughness').outputs['Color'],shader.inputs['Roughness'])
    normal=nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=strength
    links.new(image('normal_opengl').outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],shader.inputs['Normal'])

add_maps(wood,'wood_planks',color=True,strength=.4)
add_maps(plastic,'white_plaster_02',strength=.12)
add_maps(steel,'white_plaster_02',strength=.10)

def box(name,p,s,m,b=.003,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p); o=bpy.context.object; o.name=name; o.dimensions=s
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.rotation_euler.x=rot; o.data.materials.append(m)
    if b:
        mod=o.modifiers.new('edge','BEVEL'); mod.width=min(b,min(s)*.2); mod.segments=2; bpy.ops.object.modifier_apply(modifier=mod.name)
    return o

def bench():
    for y in (-.15,0,.15): box('Seat wood slat',(0,y,.46),(1.50,.135,.045),wood,.008)
    for x in (-.58,.58):
        for y in (-.16,.16): box('Bench leg',(x,y,.215),(.045,.045,.43),steel,.004)
        box('Seat cross support',(x,0,.425),(.06,.42,.025),steel)
        box('Foot cross support',(x,0,.07),(.06,.42,.035),steel)
    box('Long stretcher',(0,0,.07),(1.18,.035,.035),steel)

def crate(i,x,y,z,w,d,h):
    box('Carton '+str(i),(x,y,z+h/2),(w,d,h),card,.007)
    box('Tape top '+str(i),(x,y,z+h+.002),(w*.12,d-.012,.004),tape,.0005)
    box('Tape front '+str(i),(x,y-d/2-.002,z+h*.83),(w*.12,.004,h*.30),tape,.0005)

def stack(which):
    if which=='a':
        crate(1,-.30,0,0,.58,.42,.34); crate(2,.30,0,0,.58,.42,.34); crate(3,0,0,.34,.50,.38,.30)
    elif which=='b':
        crate(1,0,0,0,.72,.50,.36); crate(2,-.17,0,.36,.35,.42,.28); crate(3,.19,0,.36,.35,.42,.28); crate(4,0,0,.64,.38,.34,.22)
    else:
        crate(1,-.23,0,0,.44,.38,.29); crate(2,.23,0,0,.44,.38,.29); crate(3,-.23,0,.29,.44,.38,.29)

def container(opened):
    # Discrete walls surround an empty cavity; lid is physically outside the mouth when open.
    box('Case bottom',(0,0,.035),(.70,.46,.07),plastic,.008)
    for x in (-.325,.325): box('Case side',(x,0,.215),(.05,.46,.29),plastic,.006)
    for y in (-.205,.205): box('Case wall',(0,y,.215),(.60,.05,.29),plastic,.006)
    box('Inside floor',(0,0,.071),(.595,.355,.004),light,.0005)
    for x in (-.25,.25):
        for y in (-.15,.15): box('Foot',(x,y,.008),(.09,.08,.016),dark,.002)
    if opened:
        # Near-vertical lid, bottom edge at rear rim, supported by two hinge blocks.
        box('Lid panel',(0,.264,.585),(.70,.055,.46),plastic,.008)
        box('Lid inner face',(0,.232,.585),(.60,.006,.36),light,.001)
        for x in (-.25,.25):
            box('Hinge support',(x,.235,.35),(.075,.07,.07),steel,.004)
    else:
        box('Lid gasket',(0,0,.367),(.69,.45,.014),dark,.002)
        box('Lid panel',(0,0,.405),(.70,.46,.065),plastic,.008)
        for x in (-.23,.23): box('Latch',(x,-.238,.36),(.09,.025,.10),steel,.004)
        for x in (-.22,.22): box('Hinge support',(x,.238,.36),(.07,.025,.07),steel,.003)

def finalize(identifier):
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for o in meshes:
        bpy.context.view_layer.objects.active=o
        tri=o.modifiers.new('Triangulate before UV','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for f in o.data.polygons:
            n=(o.matrix_world.to_3x3()@f.normal).normalized(); axis=max(range(3),key=lambda k:abs(n[k]))
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT'); path=DEST/(identifier+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_tangents=True)
    # Repair only the mismatch demonstrated by this export's actual UV basis.
    import runpy
    correct=runpy.run_path(str(Path(__file__).with_name('stretcher_bin.py')))['correct_exported_tangents']
    correct(path)
    print('EXPORTED',identifier,len(meshes),sum(len(o.data.polygons) for o in meshes),hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    if os.environ.get('SUPPORT_SKIP_RENDER')=='1': return
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(path))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]); hi=Vector([max(p[i] for p in pts) for i in range(3)]); center=(lo+hi)/2; span=max(hi-lo)
    bpy.ops.object.camera_add(location=center+Vector((1.6,-2.5,2.5))*span); cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=span*1.65; bpy.context.scene.camera=cam
    bpy.ops.object.light_add(type='AREA',location=center+Vector((0,-2,3))*span); lamp=bpy.context.object; lamp.data.energy=500*span*span; lamp.data.shape='DISK'; lamp.data.size=4*span; lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
    scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.world.color=(.32,.32,.32); scene.render.resolution_x=800; scene.render.resolution_y=700; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.render.filepath=str(OUT/(identifier+'.png')); bpy.ops.render.render(write_still=True)
    print('BOUNDS',identifier,list(lo),list(hi),flush=True)

if __name__=='__main__':
    for name,fn in [('staff_bench_intact',bench),('medical_loot_container_closed',lambda:container(False)),('medical_loot_container_open_empty',lambda:container(True)),('hospital_supply_stack_stack_a',lambda:stack('a')),('hospital_supply_stack_stack_b',lambda:stack('b')),('hospital_supply_stack_stack_c',lambda:stack('c'))]:
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); fn(); finalize(name)
