"""Render corrected staging GLB reimported in Mixar; never publish."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; G=R/'output/plaza-clock-tower/corrected.glb'; O=R/'output/plaza-clock-tower/renders'; O.mkdir(parents=True,exist_ok=True)
def guard():
 d=json.loads((R/'ferramentas/plaza_clock_tower/ownership.json').read_text()); assert d['owner']=='water-tower-footbridge-continuous-structures' and d['asset_id']=='plaza_clock_tower'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
guard(); digest=sha(G); audit=json.loads((R/'output/plaza-clock-tower/corrected-audit.json').read_text()); assert audit['sha256']==digest and audit['status']=='PASS'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(G));assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==76
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.world.color=(.28,.28,.28)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.03));ground=bpy.context.object;m=bpy.data.materials.new('Studio');m.diffuse_color=(.25,.27,.27,1);ground.data.materials.append(m)
def light(loc,power,size):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,4))-o.location).to_track_quat('-Z','Y').to_euler()
light((6,-9,13),1600,8);light((-7,-1,10),1100,7);light((2,7,12),1800,6)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
views=[('geral',(11,-15,10),(0,0,4),10.5),('oposto',(-11,14,10),(0,0,4),10.5),('cobertura',(9,-11,16),(0,0,6.4),5.4),('mostrador',(0,-12,6.2),(0,0,5.76),2.3)]
records=[]
for name,pos,target,scale in views:
 guard();assert sha(G)==digest;cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;p=O/(name+'.png');scene.render.filepath=str(p);assert bpy.ops.render.render(write_still=True)=={'FINISHED'};records.append({'view':name,'path':str(p.relative_to(R)).replace('\\','/'),'sha256':sha(p),'glb_sha256':digest});(O/'renders.json').write_text(json.dumps(records,indent=2),encoding='utf8')
print('RENDER_OK',len(records),digest)
