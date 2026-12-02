"""Fresh GLB reimport; reference-like low camera is separate from fixed A/B."""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import hashlib
import json
import os

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'
MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()
DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()
DEST.relative_to(BASE.resolve())
if DEST.exists():raise FileExistsError('Fresh render destination required')
if not MODEL.is_file():raise FileNotFoundError(MODEL)
DEST.mkdir(parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes:raise RuntimeError('Empty GLB')
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_x=1774;scene.render.resolution_y=887;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.world=bpy.data.worlds.new('Neutral world');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.18,.20,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.35
scene.view_settings.view_transform='AgX'

def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=pos;aim(o,(0,-2,2))
area('Large overcast key',(-8,-12,11),1650,7)
area('Restrained facade fill',(8,-11,7),900,6)
area('Side sky fill',(-8,4,8),900,8)
camdata=bpy.data.cameras.new('Reference perspective');cam=bpy.data.objects.new('Reference perspective',camdata)
scene.collection.objects.link(cam);scene.camera=cam;camdata.clip_end=300
views=[]

def capture(name,pos,target,lens,auto=True):
    cam.location=pos;aim(cam,target);camdata.type='PERSP';camdata.lens=lens;camdata.shift_x=0;camdata.shift_y=0
    bpy.context.view_layer.update()
    if auto:
        p=[world_to_camera_view(scene,cam,x) for x in pts]
        xmin,xmax=min(v.x for v in p),max(v.x for v in p);ymin,ymax=min(v.y for v in p),max(v.y for v in p)
        camdata.lens*=min(.94/(xmax-xmin),.90/(ymax-ymin))
        bpy.context.view_layer.update()
        p=[world_to_camera_view(scene,cam,x) for x in pts]
        cx=(min(v.x for v in p)+max(v.x for v in p))/2;cy=(min(v.y for v in p)+max(v.y for v in p))/2
        camdata.shift_x=cx-.5;camdata.shift_y=(cy-.5)/(scene.render.resolution_x/scene.render.resolution_y)
        bpy.context.view_layer.update()
    p=[world_to_camera_view(scene,cam,x) for x in pts]
    frame=[min(v.x for v in p),min(v.y for v in p),max(v.x for v in p),max(v.y for v in p)]
    scene.render.filepath=str(DEST/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    views.append({'image':name+'.png','camera':list(cam.location),'target':list(target),'lens':camdata.lens,'shift':[camdata.shift_x,camdata.shift_y],'projected_model_aabb':frame})

if os.environ.get('GROCERY_FIXED_ONLY')=='1':
    scene.render.resolution_x=1774;scene.render.resolution_y=1050
    capture('fixed-high-diagnostic',(-13,-22,10),(0,-.8,2.2),43,auto=False)
else:
    capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)
if os.environ.get('GROCERY_RENDER_BATCH')=='1' and os.environ.get('GROCERY_FIXED_ONLY')!='1':
    capture('front-perspective',(0,-25,2.1),(0,-3.4,2.20),53)
    # Detail should show the full stair front and canopy. No roof/back inventions.
    scene.render.resolution_x=1400;scene.render.resolution_y=1200
    capture('entrance-detail',(-5.5,-14,2.5),(-2.7,-3.95,2.0),54,auto=False)
    scene.render.resolution_x=1774;scene.render.resolution_y=1050
    # Same explicit camera/lights for both v2 and v3 diagnostics, not matched to photo.
    capture('fixed-high-diagnostic',(-13,-22,10),(0,-.8,2.2),43,auto=False)
report={'model':MODEL.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'reimported_meshes':len(meshes),'images':views,'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
for item in views:item['image_sha256']=hashlib.sha256((DEST/item['image']).read_bytes()).hexdigest()
(DEST/'render-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('V3_RENDER',json.dumps(report))
