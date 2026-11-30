"""Original rural fence kit; run Mixar with --python build.py -- STATE."""
import bpy, math, sys, json, hashlib, os
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
state=sys.argv[sys.argv.index('--')+1]
assert state in ('straight','corner','gate_closed','damaged')
A=R/'assets/environment_3d/structure_completion_batch/shelter/fence'; O=R/'output/structure-completion-batch/shelter/fence'
A.mkdir(parents=True,exist_ok=True); O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
wood=bpy.data.materials.new('Weathered timber'); wood.use_nodes=True
n=wood.node_tree.nodes; l=wood.node_tree.links; bs=n.get('Principled BSDF')
base=R/'assets/residential_quality/textures/wood_planks'
paths=[base/('wood_planks_'+suffix+'_1k.jpg') for suffix in ('diff','nor_gl','rough')]
for p in paths: assert p.is_file()
for i,p in enumerate(paths):
 t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True)
 if i: t.image.colorspace_settings.name='Non-Color'
 if i==0: l.new(t.outputs['Color'],bs.inputs['Base Color'])
 if i==1:
  norm=n.new('ShaderNodeNormalMap'); norm.inputs['Strength'].default_value=.45; l.new(t.outputs['Color'],norm.inputs['Color']); l.new(norm.outputs['Normal'],bs.inputs['Normal'])
 if i==2: l.new(t.outputs['Color'],bs.inputs['Roughness'])
metal=bpy.data.materials.new('dark iron'); metal.diffuse_color=(.09,.075,.06,1); metal.use_nodes=True
metal.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=metal.diffuse_color
metal.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.65
metal.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.7

def box(name,loc,scale,mat=wood,angle=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; o.rotation_euler[2]=angle; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o

def beam(name,a,b,width,depth):
 a,b=Vector(a),Vector(b); o=box(name,(a+b)/2,(width,depth,(b-a).length)); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o

def snapped_beam(name,a,b,width,depth):
 import bmesh
 a,b=Vector(a),Vector(b); length=(b-a).length
 outline=[(-width/2,-length/2),(width/2,-length/2)]
 for i,cut in enumerate((.12,.02,.15,.05,.18,.025,.11,.0,.13)):
  outline.append((width/2-width*i/8,length/2-length*cut))
 count=len(outline);vertices=[(x,y,z) for y in (-depth/2,depth/2) for x,z in outline]
 faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]+[(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.to_mesh(mesh);bm.free()
 uv=mesh.uv_layers.new(name='UVMap')
 for f in mesh.polygons:
  axis=max(range(3),key=lambda j:abs(f.normal[j]));axes=[j for j in range(3) if j!=axis]
  for li in f.loop_indices:
   v=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(v[axes[0]],v[axes[1]])
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=(a+b)/2;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();mesh.materials.append(wood)
 return o

def post(x,y):
 box('grounded_post',(x,y,.68),(.16,.16,1.36))
 box('post_cap',(x,y,1.38),(.19,.19,.045))
def rails(a,b,prefix):
 for z in (.48,.99): beam(prefix,(a[0],a[1],z),(b[0],b[1],z),.095,.15)
if state in ('straight','damaged'):
 post(-1.35,0); post(1.35,0)
 if state=='straight': rails((-1.35,0),(1.35,0),'rail')
 else:
  beam('intact_lower',(-1.35,0,.48),(1.35,0,.48),.095,.15)
  snapped_beam('broken_rail_left',(-1.35,0,.99),(-.3,0,.88),.095,.15)
  snapped_beam('broken_rail_right',(1.35,0,.99),(.45,0,.91),.095,.15)
  snapped_beam('fallen_fragment',(-.05,-.4,.075),(.75,-.58,.105),.09,.15)
elif state=='corner':
 post(-1.35,0); post(1.35,0); post(1.35,2.7); rails((-1.35,0),(1.35,0),'rail_x'); rails((1.35,0),(1.35,2.7),'rail_y')
else:
 post(-1.35,0); post(1.35,0)
 for z in (.38,1.08): beam('gate_horizontal',(-1.20,0,z),(1.20,0,z),.09,.13)
 for x in (-1.16,1.16): box('gate_stile',(x,0,.73),(.12,.13,.8))
 beam('diagonal_brace',(-1.13,-.095,.4),(1.13,-.095,1.06),.08,.09)
 for z in (.4,1.05): box('hinge',(-1.26,-.077,z),(.23,.06,.07),metal)
 box('latch',(1.2,-.077,.75),(.24,.06,.055),metal)
bpy.ops.object.select_all(action='SELECT')
model=A/('rural_timber_fence_'+state+'.glb')
bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_tangents=True,export_apply=True)
# Mixar exporter produced reversed tangent handedness for these cube UVs;
# correct the exported attributes before reimport, then independently audit them.
import struct
raw=bytearray(model.read_bytes()); jlen=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jlen]); binary=20+jlen+8
for mesh in doc['meshes']:
 for prim in mesh['primitives']:
  acc=doc['accessors'][prim['attributes']['TANGENT']]; view=doc['bufferViews'][acc['bufferView']]; off=binary+view.get('byteOffset',0)+acc.get('byteOffset',0); stride=view.get('byteStride',16)
  assert acc['componentType']==5126 and acc['type']=='VEC4'
  for i in range(acc['count']):
   k=off+i*stride+12; w=struct.unpack_from('<f',raw,k)[0]; struct.pack_into('<f',raw,k,-w)
model.write_bytes(raw)
h=hashlib.sha256(model.read_bytes()).hexdigest()
if os.environ.get('STRUCTURE_SKIP_RENDER')=='1':
 print('EXPORTED',model,h,flush=True);raise SystemExit(0)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model)); meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
bpy.context.view_layer.update(); points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(lo+hi)/2; size=max(hi-lo)
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=20; scene.cycles.use_denoising=True; scene.render.resolution_x=1000; scene.render.resolution_y=750; scene.render.resolution_percentage=100
scene.world.color=(.24,.24,.24)
ld=bpy.data.lights.new('key','AREA'); ld.energy=500; ld.shape='DISK'; ld.size=5; ob=bpy.data.objects.new('key',ld); scene.collection.objects.link(ob); ob.location=center+Vector((2,-4,6)); ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=25,location=(0,0,-.015)); plane=bpy.context.object; plane.name='inspection_only_ground'
camd=bpy.data.cameras.new('camera'); cam=bpy.data.objects.new('camera',camd); scene.collection.objects.link(cam); scene.camera=cam; camd.type='ORTHO'
records=[]
for view,direction in [('front',(1,-3,1.5)),('back',(-1,3,1.5))]:
 cam.location=center+Vector(direction).normalized()*size*4; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); q=cam.rotation_euler.to_quaternion().inverted(); proj=[q@(p-center) for p in points]; camd.ortho_scale=max(max(abs(p.x) for p in proj)*2,max(abs(p.y) for p in proj)*2*4/3)*1.22
 # Move the same inspection light with the viewpoint; model/export is untouched.
 if view=='back':
  ob.location=center+Vector((-2,4,6)); ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 image=O/(state+'_'+view+'.png'); scene.render.filepath=str(image); bpy.ops.render.render(write_still=True); assert image.is_file(); records.append({'view':view,'file':str(image.relative_to(R)),'sha256':hashlib.sha256(image.read_bytes()).hexdigest()})
record={'id':'rural_timber_fence','state':state,'glb':str(model.relative_to(R)),'glb_sha256':h,'authoring':'original scripted geometry, Mixar bpy','images':records,'source_maps':[{'path':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths], 'imported_bounds_mixar_z_up':{'min':list(lo),'max':list(hi)},'aesthetic_approval':'pending','godot_import':'not run','collision_lod':'not implemented'}
(O/(state+'_render.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
