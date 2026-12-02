"""Reimport and render a specific owned GLB with Mixar."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2];base=(root/'output/industrial-spill-containment-bay').resolve()
claim=json.loads((root/'ferramentas/industrial_spill_containment_bay/ownership.json').read_text(encoding='utf8'))
if claim.get('asset_id')!='industrial_spill_containment_bay' or claim.get('owner')!='workshop-shed-continuous-spill-bay': raise ValueError('owner mismatch')
args=sys.argv[sys.argv.index('--')+1:];model=Path(args[0]).resolve();out=Path(args[1]).resolve()
if not model.is_relative_to(base/'rebuilds') or not model.is_file() or not out.is_relative_to(base/'renders') or out==(base/'renders') or out.exists(): raise ValueError('unsafe render path')
out.mkdir(parents=True,exist_ok=False)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(model))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32
scene.render.resolution_x=1100;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.world.color=(.22,.22,.22);scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
def cv(p):return Vector((p[0],-p[2],p[1]))
for loc,power,size in [((-3,5,4),950,5),((3,4,-3),800,4),((1,3,5),350,4)]:
 data=bpy.data.lights.new('Area','AREA');data.energy=power;data.shape='DISK';data.size=size;ob=bpy.data.objects.new('Area',data);scene.collection.objects.link(ob);ob.location=cv(loc);ob.rotation_euler=(cv((0,.15,0))-ob.location).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.cameras.new('Inspection');cam=bpy.data.objects.new('Inspection',camera);scene.collection.objects.link(cam);scene.camera=cam;camera.type='ORTHO'
views=[('frente',(-3,2.8,3.5),(0,.15,0),3.25),('verso',(2.7,3.2,-3.2),(0,.15,0),3.1),('detalhe',(-1.8,3,2.5),(0,.12,.35),1.8)]
files={}
for name,loc,target,scale in views:
 cam.location=cv(loc);cam.rotation_euler=(cv(target)-cam.location).to_track_quat('-Z','Y').to_euler();camera.ortho_scale=scale
 path=out/(name+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);files[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
(out/'manifest.json').write_text(json.dumps({'model':str(model),'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'images':files,'views':views},indent=2)+'\n',encoding='utf8')
