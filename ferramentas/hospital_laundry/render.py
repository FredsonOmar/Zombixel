"""Render a freshly reimported GLB in Mixar; never render construction scene."""
from pathlib import Path
import hashlib,json
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/hospital_laundry/hospital_laundry.glb';OUT=ROOT/'output/hospital-laundry'
owner=json.loads((ROOT/'ferramentas/hospital_laundry/ownership.json').read_text(encoding='utf8'));assert owner['token']=='77628fadaabe41f59f6d4f369b543262' and owner['owner']=='urban-street-patient-room-sequence'
OUT.mkdir(parents=True,exist_ok=True);digest=hashlib.sha256(MODEL.read_bytes()).hexdigest();meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));assert digest==meta['sha256']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(MODEL));objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objects)==meta['meshes']
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.resolution_x=1100;scene.render.resolution_y=850;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.30,.33,.36,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
for pos,energy,size in [((2,-3,8),1400,7),((-1,1,6),450,4)]:
    bpy.ops.object.light_add(type='AREA',location=pos);l=bpy.context.object;l.data.energy=energy;l.data.size=size;l.rotation_euler=(Vector((0,0,.7))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
views={'geral':((8,-11,8),(0,0,1.05),8.7),'planta':((0,0,13),(0,0,0),6.9),'maquinas':((2,-7,3.0),(-.2,1,.80),3.6),'carrinho':((5,-5,3.2),(.9,-.65,.7),3.7)};results=[]
for name,(eye,target,scale) in views.items():
    cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;path=OUT/(name+'.png');old=path.stat().st_mtime_ns if path.exists() else 0;scene.render.filepath=str(path);result=bpy.ops.render.render(write_still=True,scene=scene.name);print('RENDER_RESULT',scene.name,result,flush=True);assert 'FINISHED' in result;assert path.stat().st_mtime_ns>old and hashlib.sha256(MODEL.read_bytes()).hexdigest()==digest;results.append({'view':name,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(OUT/'render-manifest.json').write_text(json.dumps({'renderer':'Mixar Cycles; actual exported GLB freshly imported','model_sha256':digest,'meshes':len(objects),'views':results},indent=2)+'\n',encoding='utf8');print('LAUNDRY_RENDERED',digest,len(results))
