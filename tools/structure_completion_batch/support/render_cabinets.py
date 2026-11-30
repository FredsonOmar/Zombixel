import bpy
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[3]
src=root/'assets/environment_3d/structure_completion_batch/support'
out=root/'output/structure-completion-batch/support'; out.mkdir(parents=True,exist_ok=True)
names=['cleaning_cabinet_closed','cleaning_cabinet_open','wall_extinguisher_present','wall_extinguisher_empty_bracket','staff_locker_closed']
for name in names:
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(src/(name+'.glb')))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
 points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(lo+hi)/2; extent=max(hi-lo)
 bpy.ops.object.camera_add(location=center+Vector((extent*1.45,-extent*2.9,extent*1.1))); cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=extent*1.55; bpy.context.scene.camera=cam
 for loc,power,size in [(center+Vector((3,-4,6)),600,5),(center+Vector((-3,-2,4)),400,4)]:
  bpy.ops.object.light_add(type='AREA',location=loc); ob=bpy.context.object; ob.data.energy=power; ob.data.shape='DISK'; ob.data.size=size; ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=8; s.render.resolution_x=600; s.render.resolution_y=600; s.render.resolution_percentage=100; s.world.color=(.25,.25,.25); s.render.image_settings.file_format='PNG'; s.render.filepath=str(out/(name+'.png')); bpy.ops.render.render(write_still=True)
 print('RENDERED',name,flush=True)
