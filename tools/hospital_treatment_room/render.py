"""Fresh inspection of the actual treatment-room exported GLB."""
from pathlib import Path
import hashlib
import json
import math
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/hospital_treatment_room/hospital_treatment_room.glb'
OUT=ROOT/'output/hospital-treatment-room'
OUT.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256(MODEL.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert meshes
bpy.context.view_layer.update()
points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(p[i] for p in points) for i in range(3)])
hi=Vector([max(p[i] for p in points) for i in range(3)])
center=(lo+hi)/2
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
scene.render.resolution_y=1000
scene.render.resolution_percentage=100
scene.world.use_nodes=True
background=scene.world.node_tree.nodes['Background']
background.inputs['Color'].default_value=(.57,.65,.74,1)
background.inputs['Strength'].default_value=.45
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.1
for name,pos,energy,size in [('Key',(1,-3,7),1100,6),('Fill',(-1,0,5),350,4)]:
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.shape='DISK'
    data.size=size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(Vector((0,.3,1))-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,lo.z-.02))
ground=bpy.context.object
material=bpy.data.materials.new('Inspection ground, not exported')
material.use_nodes=True
material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.20,.22,.22,1)
material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
ground.data.materials.append(material)
data=bpy.data.cameras.new('Inspection camera')
cam=bpy.data.objects.new('Inspection camera',data)
scene.collection.objects.link(cam)
scene.camera=cam
data.type='ORTHO'
records=[]
views=[('hero',(8,-10,8),center,None),('front',(0,-12,5.8),center,None),('detail',(3,-6,3.7),Vector((-.60,.35,.93)),3.55)]
for name,position,target,scale in views:
    cam.location=position
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    rotation=cam.rotation_euler.to_quaternion().inverted()
    projected=[rotation@(p-target) for p in points]
    aspect=scene.render.resolution_x/scene.render.resolution_y
    data.ortho_scale=scale or max(2*max(abs(p.x) for p in projected),2*max(abs(p.y) for p in projected)*aspect)*1.12
    path=OUT/(name+'.png')
    previous=path.stat().st_mtime_ns if path.exists() else 0
    scene.render.filepath=str(path)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_mtime_ns>previous
    records.append({'view':name,'file':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
assert hashlib.sha256(MODEL.read_bytes()).hexdigest()==digest
(OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar / Cycles','meshes':len(meshes),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),'bounds_mixar_xyz':[list(lo),list(hi)],'images':records},indent=2),encoding='utf-8')
print('TREATMENT_RENDERS_COMPLETE',digest,flush=True)
