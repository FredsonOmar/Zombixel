from pathlib import Path
import bpy,hashlib,json
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); A=R/'assets/environment_3d/structure_completion_batch/architecture/surfaces'; O=R/'output/structure-completion-batch/architecture/surfaces'; O.mkdir(parents=True,exist_ok=True)
records=[]
for path in sorted(A.glob('*.glb')):
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); digest=hashlib.sha256(path.read_bytes()).hexdigest(); bpy.ops.import_scene.gltf(filepath=str(path)); meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
 bpy.context.view_layer.update(); points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(lo+hi)/2
 s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=12; s.cycles.use_denoising=True; s.render.resolution_x=800; s.render.resolution_y=650; s.render.resolution_percentage=100; s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.65,.69,.72,1); s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
 ceiling='ceiling' in path.name; sign=-1 if ceiling else 1
 for name,pos,energy,size in [('key',(0,-2,3*sign),450,3),('fill',(2,1,2*sign),180,2)]:
  d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.shape='DISK'; d.size=size; o=bpy.data.objects.new(name,d); s.collection.objects.link(o); o.location=pos; o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
 d=bpy.data.cameras.new('Camera'); cam=bpy.data.objects.new('Camera',d); s.collection.objects.link(cam); s.camera=cam; d.type='ORTHO'; cam.location=center+Vector((1.6,-2.3,3.4*sign)); cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 for view,scale in [('whole',1.95),('detail',.95)]:
  d.ortho_scale=scale; image=O/(path.stem+'__'+view+'.png'); s.render.filepath=str(image); assert 'FINISHED' in bpy.ops.render.render(write_still=True); assert image.exists(); records.append({'model':path.relative_to(R).as_posix(),'model_sha256':digest,'view':view,'path':image.relative_to(R).as_posix(),'sha256':hashlib.sha256(image.read_bytes()).hexdigest()})
 assert digest==hashlib.sha256(path.read_bytes()).hexdigest()
(O/'render-manifest.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
