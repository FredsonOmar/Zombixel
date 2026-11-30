"""Native camera parity for diagnosis37, no import/render/model mutation."""
import json,hashlib
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-37'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=json.loads((OUT/'projection-diagnosis37.json').read_text());fpath=Path(report['inputs']['camera']['path']);assert sha(fpath)==report['inputs']['camera']['sha256'];fit=json.loads(fpath.read_text())
scene=bpy.context.scene;scene.render.resolution_x=576;scene.render.resolution_y=1024;scene.render.resolution_percentage=100;scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
camera=bpy.data.objects.new('diagnosis37_camera',bpy.data.cameras.new('diagnosis37_camera'));scene.collection.objects.link(camera);scene.camera=camera
right=Vector(fit['camera_right']);up=Vector(fit['camera_up']);back=-Vector(fit['camera_forward']);matrix=Matrix((right,up,back)).transposed().to_4x4();matrix.translation=Vector(fit['camera_xyz']);camera.matrix_world=matrix
camera.data.sensor_fit='HORIZONTAL';camera.data.sensor_width=36;camera.data.lens=fit['lens_mm_for_horizontal_sensor'];camera.data.shift_x=camera.data.shift_y=0
bpy.context.view_layer.update();points=[]
for xyz in report['world_blender_xyz']:
    p=world_to_camera_view(scene,camera,Vector(xyz));points.append([p.x*576,(1-p.y)*1024])
error=max(abs(a-b) for p,q in zip(points,report['baseline_pixels']) for a,b in zip(p,q));assert error<.002,error
result={'native_camera_projection_pixels':points,'max_abs_error_pixels':error,'blender_compatible_host':bpy.app.version_string,'script_sha256':sha(__file__),'diagnosis_sha256':sha(OUT/'projection-diagnosis37.json'),'limits':'Only camera math parity; no newrender/model or physicalcalibration.'}
target=OUT/'native-projection37.json';assert not target.exists();target.write_text(json.dumps(result,indent=2),encoding='utf-8');print('NATIVE_PROJECTION37_OK',error)
