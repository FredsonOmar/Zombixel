"""Render the exported GLB, never a separate source approximation."""
from pathlib import Path
import hashlib
import json
import math
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT/'assets/environment_3d/hospital_laboratory/laboratorio_hospitalar.glb'
OUT = ROOT/'output/hospital-laboratory'
OUT.mkdir(parents=True,exist_ok=True)
digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert meshes
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)])
hi=Vector([max(p[i] for p in pts) for i in range(3)])
center=(lo+hi)/2
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
scene.render.resolution_y=1000
scene.render.resolution_percentage=100
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.57,.65,.74,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.1
for name,kind,location,energy,size in [('large softbox','AREA',(1,-3,7),1100,6),('fill','AREA',(-1,0,5),350,4)]:
    light=bpy.data.lights.new(name,kind)
    light.energy=energy
    light.shape='DISK'
    light.size=size
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=location
    obj.rotation_euler=(Vector((0,1,1))-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,lo.z-.02))
ground=bpy.context.object
m=bpy.data.materials.new('Neutral inspection ground, not asset')
m.use_nodes=True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.20,.22,.22,1)
m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
ground.data.materials.append(m)
cd=bpy.data.cameras.new('Inspection camera')
cam=bpy.data.objects.new('Inspection camera',cd)
scene.collection.objects.link(cam)
scene.camera=cam
cd.type='ORTHO'
records=[]
views=[('hero',(8,-10,8),center,None),('front',(0,-12,5.8),center,None),('detail',(3,-5,3.8),Vector((-.35,1.42,1.15)),3.85),('construction',(-8,8,8),center,None)]
for name,position,target,detail_scale in views:
    cam.location=position
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_quaternion().inverted()
    projected=[rot@(p-target) for p in pts]
    aspect=scene.render.resolution_x/scene.render.resolution_y
    cd.ortho_scale=detail_scale or max(2*max(abs(p.x) for p in projected),2*max(abs(p.y) for p in projected)*aspect)*1.12
    path=OUT/(name+'.png')
    before=path.stat().st_mtime_ns if path.exists() else 0
    scene.render.filepath=str(path)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_mtime_ns>before
    records.append({'view':name,'file':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
assert hashlib.sha256(MODEL.read_bytes()).hexdigest()==digest
(OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar / Cycles','meshes':len(meshes),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),'bounds_mixar_xyz':[list(lo),list(hi)],'images':records},indent=2),encoding='utf-8')
print('LAB_RENDERS_COMPLETE',digest,flush=True)
