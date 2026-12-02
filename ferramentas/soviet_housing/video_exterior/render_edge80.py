"""Actual candidate80 trim-tone GLB under approximate top-reference camera70 only."""
import hashlib
import json
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'edge-tone80'
ADAPTER=Path(__file__).with_name('render_canopy65.py')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fit=json.loads((BASE/'camera-study70/camera70.json').read_text())
fit['model']={'path':str(OUT/'candidate-refined/bloco_baixo_video_envelhecido.glb'),'sha256':sha(OUT/'candidate-refined/bloco_baixo_video_envelhecido.glb')}
assert sha(fit['model']['path'])==fit['model']['sha256']
source=ADAPTER.read_text()


def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)


replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')", "variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')", "case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'", "models = ROUND/'edge-tone80/candidate-refined'")
replace("folder = ROUND/'captures'/case/variant", "folder = ROUND/'edge-tone80/capture-refined'")
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))", "(('top_reference70',Vector((0,-1,1)),1),)")
replace("'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50)", "'top_reference70': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50)")
replace("replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 1200')", "replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 1536')")
replace("replace('scene.render.resolution_y = 820','scene.render.resolution_y = 900')", "replace('scene.render.resolution_y = 820','scene.render.resolution_y = 1024')")
replacement="""        camera_data.lens=%r
        camera_data.sensor_width=36
        camera_data.sensor_fit='HORIZONTAL'
        rotation=__import__('mathutils').Matrix((Vector(%r),Vector(%r),-Vector(%r))).transposed().to_4x4()
        rotation.translation=Vector(%r)
        camera.matrix_world=rotation
        target=camera.location+Vector(%r)"""%(fit['lens_mm'],fit['camera_right'],fit['camera_up'],fit['camera_forward'],fit['camera_xyz'],fit['camera_forward'])
replace('        camera_data.lens=lens\n        aim(camera,target)',replacement)
ns={'__file__':str(ADAPTER),'__name__':'camera70_adapter'}
exec(compile(source,str(ADAPTER),'exec'),ns)
scene=bpy.context.scene
pixels=[]
for point in fit['landmarks_blender_xyz']:
    p=world_to_camera_view(scene,scene.camera,Vector(point))
    pixels.append([p.x*1536,(1-p.y)*1024])
parity=max(abs(a-b) for p,q in zip(pixels,fit['fitted_pixels']) for a,b in zip(p,q))
assert parity<.03,parity
assert sha(fit['model']['path'])==fit['model']['sha256']
path=OUT/'capture-refined/manifest.json';manifest=json.loads(path.read_text())
manifest['edge80_adapter_sha256']=sha(__file__)
manifest['camera70_fit_sha256']=sha(BASE/'camera-study70/camera70.json')
manifest['native_pixels']=pixels
manifest['projection_parity_max_abs_pixels']=parity
manifest['purpose']='Approximate reference top camera, candidate80 trim-only colour factor with fixed camera70. Only selected edge112 triangle material role changed; existing geometry/34images/roof79/foliage/camera/light fixed; not recovered original lens.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('CAMERA70_NATIVE_PARITY',parity,flush=True)
