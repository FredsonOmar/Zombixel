"""Additional low-angle rack inspection, preserving the four-view manifest."""
from pathlib import Path
import bpy,hashlib,json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/bicycle-parking-shelter'
MODEL=ROOT/'assets/environment_3d/bicycle_parking_shelter/bicicletario_coberto.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(MODEL);assert before=='18c45e4a97b3511e94f29a593f0dcf8279c09e928d3f348e019b81c2d928ee02'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update()
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.world=bpy.data.worlds.new('Rack inspection world');scene.world.color=(.3,.3,.3)
def area(loc,energy,size):
 d=bpy.data.lights.new('Rack inspection light','AREA');d.energy=energy;d.size=size;o=bpy.data.objects.new(d.name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.8))-o.location).to_track_quat('-Z','Y').to_euler()
area((1,-4,6),1500,6);area((-4,-2,3),900,5);area((1,4,5),1100,5)
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,-.015));floor=bpy.context.object;mat=bpy.data.materials.new('Inspection floor');mat.diffuse_color=(.4,.4,.4,1);floor.data.materials.append(mat)
d=bpy.data.cameras.new('Low rack camera');camera=bpy.data.objects.new(d.name,d);scene.collection.objects.link(camera);scene.camera=camera;d.type='ORTHO';d.ortho_scale=6.1
camera.location=(3.8,-7,1.65);target=Vector((0,0,.75));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
path=OUT/'racks-detail.png';scene.render.filepath=str(path);result=bpy.ops.render.render(write_still=True,scene=scene.name);assert 'FINISHED' in result and path.is_file() and sha(MODEL)==before
(OUT/'racks-detail-report.json').write_text(json.dumps({'model_sha256':before,'script_sha256':sha(Path(__file__)),'image':'racks-detail.png','image_sha256':sha(path),'camera':list(camera.location),'target':list(target),'view':'Low view under canopy; original roof and geometry unchanged','engine':'Mixar EEVEE'},indent=2),encoding='utf-8')
print('RACK_DETAIL_WRITTEN',path)
