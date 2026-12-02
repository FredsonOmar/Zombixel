"""Render staged GLB re-imported into Mixar; produces the four review views."""
from pathlib import Path
import bpy, math, json, hashlib, os
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/Path(os.environ.get('SOVIET_GROCERY_MODEL','output/soviet-grocery-store/staging/soviet_grocery_store.glb'))
OUT=ROOT/Path(os.environ.get('SOVIET_GROCERY_RENDER_DIR','output/soviet-grocery-store/staging/renders')); OUT.mkdir(parents=True,exist_ok=True)
if not MODEL.is_file(): raise FileNotFoundError(MODEL)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: raise RuntimeError('Reimported GLB has no meshes')
pts=[o.matrix_world@Vector(corner) for o in meshes for corner in o.bound_box]
lo=Vector((min(p[i] for p in pts) for i in range(3))); hi=Vector((max(p[i] for p in pts) for i in range(3))); center=(lo+hi)/2
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=32
scene.render.resolution_x=1500; scene.render.resolution_y=1050; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
scene.world=bpy.data.worlds.new('Neutral dark studio world'); scene.world.color=(.055,.055,.055); scene.view_settings.view_transform='AgX'
# Ground plane is presentation-only and not exported with the model.
groundmat=bpy.data.materials.new('Studio neutral ground'); groundmat.diffuse_color=(.055,.058,.055,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(center.x,center.y,lo.z-.035)); ground=bpy.context.object; ground.name='RENDER ONLY - ground'; ground.data.materials.append(groundmat)
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,size,target):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=size
    o=bpy.data.objects.new(name,data); scene.collection.objects.link(o); o.location=loc; aim(o,target)
area('Key softbox',(-8,-12,14),1700,9,center); area('Front fill',(10,-8,8),1100,8,center); area('Roof rim',(2,8,12),1500,7,center)
def camera(name,loc,target,ortho,path):
    data=bpy.data.cameras.new(name); ob=bpy.data.objects.new(name,data); scene.collection.objects.link(ob); ob.location=loc; aim(ob,target); data.type='ORTHO'; data.ortho_scale=ortho; scene.camera=ob
    scene.render.filepath=str(path); bpy.ops.render.render(write_still=True)
# Front is -Y; left/end is -X. Full hero and unobstructed architecture.
span=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
camera('Hero front left',(center.x-13,center.y-18,center.z+9),center,span*1.55,OUT/'hero-front-left.png')
camera('Roof survey',(center.x-7,center.y-11,center.z+25),center,span*1.62,OUT/'roof-overview.png')
camera('Entrance detail',(center.x-2.4,center.y-10,center.z+3.2),(0,-4.5,2.25),7.1,OUT/'entrance-detail.png')
camera('Rear inferred view',(center.x+13,center.y+17,center.z+8),center,span*1.60,OUT/'rear-inferred.png')
report={'model':str(MODEL.relative_to(ROOT)).replace('\\','/'),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'reimported_meshes':len(meshes),'rendered':[p.name for p in sorted(OUT.glob('*.png'))]}
(OUT/'render-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('REIMPORT_RENDER',json.dumps(report))
