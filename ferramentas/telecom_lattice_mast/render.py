"""Render audited exported GLB in Mixar; inspection lights/ground are not asset geometry."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 if json.loads((R/'ferramentas/telecom_lattice_mast/ownership.json').read_text())['owner']!='water-tower-footbridge-continuous-structures': raise RuntimeError('ownership mismatch')
 glb=R/'assets/environment_3d/telecom_lattice_mast/mastro_telecom.glb'; out=R/'output/telecom-lattice-mast'; out.mkdir(parents=True,exist_ok=True)
 digest=hashlib.sha256(glb.read_bytes()).hexdigest(); audit=json.loads((out/'audit.json').read_text())
 if audit['status']!='PASS' or audit['sha256']!=digest: raise RuntimeError('Final model not audited')
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(glb));bpy.context.view_layer.update()
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2
 s=bpy.context.scene;s.render.engine='CYCLES';s.render.threads_mode='FIXED';s.render.threads=4;s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=900;s.render.resolution_y=1200;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.world.color=(.22,.22,.22)
 s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.65,.70,.75,1);s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.38
 s.view_settings.view_transform='AgX'
 def light(name,loc,power,size):
  d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
 light('key',Vector((4,-7,10)),1800,7);light('fill',Vector((-6,4,7)),1100,7)
 bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.015));ground=bpy.context.object;ground.name='inspection_ground_NOT_IN_ASSET';m=bpy.data.materials.new('ground');m.diffuse_color=(.16,.17,.16,1);ground.data.materials.append(m)
 cd=bpy.data.cameras.new('camera');cd.type='ORTHO';cam=bpy.data.objects.new('camera',cd);s.collection.objects.link(cam);s.camera=cam
 records=[]
 for name,direction,target,scale in [('geral',(11,-15,6),center,0),('oposta',(-11,15,6),center,0),('detalhe_suportes',(4,-6,2),Vector((0,0,9.15)),4.2)]:
  cam.location=target+Vector(direction);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=scale if scale else max(max((cam.rotation_euler.to_quaternion().inverted()@(p-center)).y for p in pts)-min((cam.rotation_euler.to_quaternion().inverted()@(p-center)).y for p in pts),(max((cam.rotation_euler.to_quaternion().inverted()@(p-center)).x for p in pts)-min((cam.rotation_euler.to_quaternion().inverted()@(p-center)).x for p in pts))*1200/900)*1.18
  path=out/(name+'.png');s.render.filepath=str(path);old=path.stat().st_mtime_ns if path.exists() else 0;bpy.ops.render.render(write_still=True)
  if not path.exists() or path.stat().st_mtime_ns<=old: raise RuntimeError('No fresh render')
  records.append({'view':name,'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 if hashlib.sha256(glb.read_bytes()).hexdigest()!=digest: raise RuntimeError('GLB changed')
 (out/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar Cycles; reimported final GLB','images':records},indent=2)+'\n',encoding='utf8')
 print('RENDERED',json.dumps(records))
if __name__=='__main__': main()
