"""Reimport exact exported GLB into Mixar and render one fresh selected view."""
import bpy, math, json, hashlib, os
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/neighborhood_shop/neighborhood_shop.glb'
OUT=ROOT/'output/neighborhood-shop'; OUT.mkdir(parents=True,exist_ok=True)
h=hashlib.sha256(MODEL.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: raise RuntimeError('No imported meshes')
bpy.context.view_layer.update()
p=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=[min(v[i] for v in p) for i in range(3)]; hi=[max(v[i] for v in p) for i in range(3)]
triangles=sum(sum(len(poly.vertices)-2 for poly in o.data.polygons) for o in meshes)
materials=set(s.material.name for o in meshes for s in o.material_slots if s.material)
print('AUDIT',len(meshes),triangles,len(materials),lo,hi,flush=True)
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=20; scene.cycles.use_denoising=True
scene.render.resolution_x=1100; scene.render.resolution_y=760; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
sun_data=bpy.data.lights.new('inspection sun','SUN'); sun_data.energy=2.5; sun_data.angle=.08
sun=bpy.data.objects.new('inspection sun',sun_data); scene.collection.objects.link(sun)
sun.rotation_euler=(math.radians(25),math.radians(-30),math.radians(-25))
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,lo[2]-.025))
ground=bpy.context.object; gm=bpy.data.materials.new('inspection ground'); gm.diffuse_color=(.22,.21,.19,1); ground.data.materials.append(gm)
camdata=bpy.data.cameras.new('inspection camera'); cam=bpy.data.objects.new('inspection camera',camdata); scene.collection.objects.link(cam); scene.camera=cam
camdata.type='ORTHO'
views={'front_3quarter':((-12,-17,8),(0,0,1.7),12.4), 'rear_roof':((12,15,13),(0,0,1.9),13.0), 'facade_detail':((-5,-12,4.1),(-1.1,-2.6,1.6),6.6)}
name=os.environ.get('SHOP_VIEW')
if name not in views: raise ValueError('SHOP_VIEW must name one requested view')
pos,target,scale=views[name]; cam.location=pos; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); camdata.ortho_scale=scale
output=OUT/(name+'.png'); before=output.stat().st_mtime_ns if output.exists() else 0
scene.render.filepath=str(output); result=bpy.ops.render.render(write_still=True)
if 'FINISHED' not in result or not output.is_file() or output.stat().st_mtime_ns<=before: raise RuntimeError('Render not fresh')
if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=h: raise RuntimeError('Model changed during render')
report={'model_sha256':h,'mesh_objects':len(meshes),'triangles':triangles,'materials':len(materials),'bounds_mixar_xyz':[lo,hi],'view':name,'png_sha256':hashlib.sha256(output.read_bytes()).hexdigest()}
(OUT/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('RENDER OK',json.dumps(report),flush=True)
