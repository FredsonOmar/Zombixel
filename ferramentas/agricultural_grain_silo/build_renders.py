import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); G=R/'assets/environment_3d/agricultural_grain_silo/silo_agricola.glb'; O=R/'output/agricultural-grain-silo/renders'; O.mkdir(parents=True,exist_ok=True)
def guard(): assert json.loads((R/'ferramentas/agricultural_grain_silo/ownership.json').read_text())['owner']=='walled_gateway_laboratory_sequence'
guard(); digest=hashlib.sha256(G.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(G))
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True; scene.render.resolution_x=900; scene.render.resolution_y=900; scene.render.resolution_percentage=100; scene.world.color=(.28,.28,.28)
# photographic studio ground not exported
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.03)); ground=bpy.context.object; ground.name='Studio ground'; m=bpy.data.materials.new('Studio'); m.diffuse_color=(.25,.27,.27,1); ground.data.materials.append(m)
def light(loc,power,size):
 bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.data.energy=power; o.data.shape='DISK'; o.data.size=size; o.rotation_euler=(Vector((0,0,4))-o.location).to_track_quat('-Z','Y').to_euler()
light((6,-9,13),1600,8); light((-7,-1,10),1100,7); light((2,7,12),1800,6)
bpy.ops.object.camera_add(); cam=bpy.context.object; scene.camera=cam; cam.data.type='ORTHO'
views=[('conjunto',(11,-15,10),(0,0,4),11.0),('oposto',(-11,14,9),(0,0,4),11),('cobertura',(9,-11,14),(0,0,6),8.4),('detalhe',(5,-12,7),(0,-2,3.8),8.5)]
records=[]
for name,pos,target,scale in views:
 cam.location=pos; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=scale; scene.render.filepath=str(O/(name+'.png')); guard(); bpy.ops.render.render(write_still=True); p=O/(name+'.png'); records.append({'view':name,'image':str(p.relative_to(R)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'glb_sha256':digest})
guard(); (O/'renders.json').write_text(json.dumps(records,indent=2),encoding='utf8'); print('RENDER_OK',len(records))
