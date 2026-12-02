"""Mixar background: reimport actual GLBs and render independent inspections."""
import bpy, math, os, hashlib, json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; src=R/'assets/environment_3d/hospital_corridor_kit'; out=R/'output/hospital-corridor-kit'; out.mkdir(parents=True,exist_ok=True)
name=os.environ.get('CORRIDOR_VIEW','straight'); names=['straight','corner_L','junction_T','cross']; assert name in names+['composition','detail']
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
items=names if name=='composition' else ['junction_T' if name=='detail' else name]
positions=[(-5,-5),(5,-5),(-5,5),(5,5)] if name=='composition' else [(0,0)]
records=[]
for item,(x,y) in zip(items,positions):
    path=src/(item+'.glb'); h=hashlib.sha256(path.read_bytes()).hexdigest(); before=set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath=str(path)); imported=set(bpy.context.scene.objects)-before
    roots=[o for o in imported if o.parent not in imported]
    for o in roots: o.location.x+=x; o.location.y+=y
    records.append({'model':item,'sha256':h,'objects':len(imported)})
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.use_denoising=True; s.render.resolution_x=1200; s.render.resolution_y=900; s.render.resolution_percentage=100
s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
ld=bpy.data.lights.new('audit sun','SUN'); ld.energy=2.2; ld.angle=.15; ob=bpy.data.objects.new('audit sun',ld); s.collection.objects.link(ob); ob.rotation_euler=(math.radians(25),math.radians(-28),math.radians(-35))
ld=bpy.data.lights.new('softbox','AREA'); ld.energy=2500; ld.shape='DISK'; ld.size=16; ob=bpy.data.objects.new('softbox',ld); s.collection.objects.link(ob); ob.location=(0,0,14)
cd=bpy.data.cameras.new('camera'); cam=bpy.data.objects.new('camera',cd); s.collection.objects.link(cam); s.camera=cam; cd.type='ORTHO'
if name=='composition': pos=(25,-34,44); target=(0,0,0); scale=31
elif name=='detail': pos=(7,-10,8); target=(0,-.6,1); scale=8
else: pos=(12,-16,18); target=(0,0,1); scale=13.5
cam.location=pos; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=scale
f=out/(name+'.png'); old=f.stat().st_mtime_ns if f.exists() else 0; s.render.filepath=str(f); assert 'FINISHED' in bpy.ops.render.render(write_still=True); assert f.exists() and f.stat().st_mtime_ns>old
for rec in records: assert hashlib.sha256((src/(rec['model']+'.glb')).read_bytes()).hexdigest()==rec['sha256']
(out/(name+'.json')).write_text(json.dumps({'render':'Mixar Cycles, GLB reimport','models':records,'image_sha256':hashlib.sha256(f.read_bytes()).hexdigest()},indent=2))
print('FRESH',name,flush=True)
