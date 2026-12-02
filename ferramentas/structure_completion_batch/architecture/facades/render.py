from pathlib import Path
import bpy,json,hashlib,os
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); A=R/'assets/environment_3d/structure_completion_batch/architecture/facades'; O=R/'output/structure-completion-batch/architecture/facades'
only=os.environ.get('FACADE_ONLY')
records=[x for x in json.loads((O/'renders.json').read_text()) if only and only not in x['model']] if only and (O/'renders.json').exists() else []
for model in sorted(A.glob((only+'__intact.glb') if only else '*.glb')):
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(model)); meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
 bpy.context.view_layer.update(); points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]; lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(hi+lo)/2
 scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.cycles.use_denoising=True; scene.render.resolution_x=1000; scene.render.resolution_y=800; scene.render.resolution_percentage=100; scene.world.color=(.3,.3,.3); scene.world.use_nodes=True; bg=scene.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.65,.7,.75,1); bg.inputs['Strength'].default_value=.55
 for name,pos,power in [('Key',(0,-4,6),800),('Fill',(3,3,5),600)]:
  data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=5; ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob); ob.location=pos; ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 data=bpy.data.cameras.new('camera'); cam=bpy.data.objects.new('camera',data); scene.collection.objects.link(cam); scene.camera=cam; data.type='ORTHO'
 views=[('whole',Vector((4,-7,4)),center,4.7 if 'corner' in model.name else 4.0)]
 
 if 'window' in model.name: views.append(('opening_detail',Vector((1.2,-5,3)),Vector((0,0,1.65)),2.3))
 digest=hashlib.sha256(model.read_bytes()).hexdigest()
 for name,pos,target,scale in views:
  cam.location=pos; cam.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler(); data.ortho_scale=scale; path=O/(model.stem+'__'+name+'.png'); scene.render.filepath=str(path); assert 'FINISHED' in bpy.ops.render.render(write_still=True); records.append({'model':str(model.relative_to(R)),'model_sha256':digest,'view':name,'path':str(path.relative_to(R)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bounds_mixar_xyz':[list(lo),list(hi)],'mesh_count':len(meshes)})
(O/'renders.json').write_text(json.dumps(records,indent=2),encoding='utf-8'); print('RENDERS_COMPLETE',len(records),flush=True)
