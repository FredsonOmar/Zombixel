"""Fresh Mixar renders of the exported patient-room GLB, not the construction scene."""
from pathlib import Path
import hashlib
import json
import math
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/hospital_patient_room/hospital_patient_room.glb'
OUT=ROOT/'output/hospital-patient-room';OUT.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256(MODEL.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(objects)==json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))['meshes']
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=1100;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.30,.33,.36,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
bpy.ops.object.light_add(type='AREA',location=(2,-3,8));key=bpy.context.object;key.data.energy=1400;key.data.shape='DISK';key.data.size=7
key.rotation_euler=(Vector((0,0,.7))-key.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(-1,1,6));fill=bpy.context.object;fill.data.energy=450;fill.data.size=4
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
views={'geral':((8,-11,8),(0,0,1.2),9.7),'cama':((3.2,-5.4,3.8),(-.65,.25,.8),3.8),'planta':((0,0,13),(0,0,0),7.5),'cortina':((4.5,-2,3.2),(1.48,1.1,1.35),3.6)}
records=[]
for name,(eye,target,scale) in views.items():
    camera.location=eye;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
    path=OUT/(name+'.png');old=path.stat().st_mtime_ns if path.exists() else 0
    scene.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert path.stat().st_mtime_ns>old and hashlib.sha256(MODEL.read_bytes()).hexdigest()==digest
    records.append({'view':name,'image_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'file':path.name})
(OUT/'render-manifest.json').write_text(json.dumps({'renderer':'Mixar Cycles; actual exported GLB reimported','model_sha256':digest,'meshes':len(objects),'views':records},indent=2),encoding='utf-8')
print('PATIENT_ROOM_RENDERED',digest,len(records))
