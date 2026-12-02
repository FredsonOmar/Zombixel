"""Reimport the actual deliverable and render fresh audit views in Mixar."""
import bpy, math, json, hashlib, os
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; p=R/'assets/environment_3d/hospital_entrance/hospital_entrance.glb'; out=R/'output/hospital-entrance'; out.mkdir(parents=True,exist_ok=True)
h=hashlib.sha256(p.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p))
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert objs
bpy.context.view_layer.update(); points=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; lo=[min(v[i] for v in points) for i in range(3)]; hi=[max(v[i] for v in points) for i in range(3)]
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.use_denoising=True; s.render.resolution_x=1200; s.render.resolution_y=850; s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.55
ld=bpy.data.lights.new('inspection sun','SUN'); ld.energy=2.5; ld.angle=.1; light=bpy.data.objects.new('inspection sun',ld); s.collection.objects.link(light); light.rotation_euler=(math.radians(25),math.radians(-30),math.radians(-25))
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,lo[2]-.03)); bpy.context.object.data.materials.append(bpy.data.materials.new('inspection ground'))
cd=bpy.data.cameras.new('camera'); cam=bpy.data.objects.new('camera',cd); s.collection.objects.link(cam); s.camera=cam; cd.type='ORTHO'
views={'front':((-15,-23,12),(0,-1,2),16.8),'rear_roof':((14,18,15),(0,0,2),16.8),'detail':((-5,-15,6),(0,-3.4,1.7),7.3)}
name=os.environ['HOSPITAL_VIEW']; pos,target,scale=views[name]; cam.location=pos; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=scale
f=out/(name+'.png'); old=f.stat().st_mtime_ns if f.exists() else 0; s.render.filepath=str(f); assert 'FINISHED' in bpy.ops.render.render(write_still=True); assert f.exists() and f.stat().st_mtime_ns>old and hashlib.sha256(p.read_bytes()).hexdigest()==h
(out/(name+'.json')).write_text(json.dumps({'view':name,'glb_sha256':h,'image_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'objects':len(objs),'triangles':sum(sum(len(poly.vertices)-2 for poly in o.data.polygons) for o in objs),'bounds_mixar_xyz':[lo,hi]},indent=2))
print('FRESH RENDER',name,h,flush=True)
