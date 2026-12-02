"""Real GLB comparison render with approximate fitted camera; fixed16 camera/light; candidate62."""
import hashlib,json,os
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-62'
CORE=ROOT/'ferramentas/soviet_housing/render.py';FIT=OUT.parent/'review-16/camera-fit16-constrained.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fit=json.loads(FIT.read_text());variant=os.environ.get('VIEW62_VARIANT','video_envelhecido')
assert variant in ('video_conservado','video_envelhecido')
assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
baseline=json.loads((OUT/'baseline-review61/output/soviet-housing-video-exterior/review-61/final/manifest.json').read_text())
current=json.loads((OUT.parent/'review-61/final-review-61.json').read_text())
model=OUT/'candidate'/('bloco_baixo_'+variant+'.glb')
model_hash=sha(model)
assert sha(model)==model_hash
final=OUT/'final';final.mkdir(exist_ok=True)
source=CORE.read_text().split("if __name__=='__main__':")[0]
source=source.replace("path = ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_' + variant + '.glb')","path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(OUT/'candidate'))
def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)
replace("OUT = ROOT / 'output/soviet-housing-low'",'OUT = Path(%r)'%str(final))
replace('scene.cycles.samples = 48','scene.cycles.samples = 24')
replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 576')
replace('scene.render.resolution_y = 820','scene.render.resolution_y = 1024')
replace('    width, depth, height = hi - lo','    lo, hi = BASE_LO.copy(), BASE_HI.copy()\n    center = (lo + hi) / 2\n    width, depth, height = hi - lo')
start=source.index('    for label, direction, scale in (');end=source.index('        selected_views=',start)
source=source[:start]+"    for label,direction,scale in (('reference_fit',Vector((0,-1,.1)),18.),):\n"+source[end:]
replace('        camera_data.ortho_scale = scale',"        camera_data.ortho_scale = scale\n        sun_data.energy=1.0\n        sun_data.angle=.20\n        background.inputs['Strength'].default_value=.25\n        apply_fitted_camera(scene,camera)")
for key in ('HOUSING_VIEWS','HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):os.environ.pop(key,None)
projection={}
def actual_projection(scene,camera):
    bpy.context.view_layer.update();points=[]
    for xyz in fit['world_blender_xyz']:
        p=world_to_camera_view(scene,camera,Vector(xyz));points.append([p.x*576,(1-p.y)*1024])
    return points

def apply_fitted_camera(scene,camera):
    old=next(v for r in baseline['records'] if r['variant']==variant for v in r['renders'] if v['view']=='hero_vertical')
    camera.location=Vector(old['camera_xyz']);camera.rotation_euler=(Vector(old['target_xyz'])-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.sensor_fit='AUTO';camera.data.lens=32
    projection['baseline_native_pixels']=actual_projection(scene,camera)
    # Camera local X=right, Y=up, Z=-forward. No render-time geometry mutation; candidate62rightpierfront2facesreuseexistingpaint61; allgeometrycamera/lightfixed61.
    right=Vector(fit['camera_right']);up=Vector(fit['camera_up']);back=-Vector(fit['camera_forward'])
    rotation=Matrix((right,up,back)).transposed().to_4x4();rotation.translation=Vector(fit['camera_xyz'])
    camera.matrix_world=rotation;camera.data.sensor_fit='HORIZONTAL';camera.data.sensor_width=36
    camera.data.lens=fit['lens_mm_for_horizontal_sensor'];camera.data.shift_x=0;camera.data.shift_y=0
    projection['fitted_native_pixels']=actual_projection(scene,camera)
    parity=max(abs(a-b) for p,q in zip(projection['fitted_native_pixels'],fit['fitted_projected_pixels']) for a,b in zip(p,q))
    projection['analytic_native_max_abs_error_pixels']=parity
    assert parity<.02,('pinhole/native projection mismatch',parity)

ns={'__file__':str(CORE),'__name__':'reference16_render','BASE_LO':Vector(baseline['baseline_bounds'][0]),'BASE_HI':Vector(baseline['baseline_bounds'][1]),'apply_fitted_camera':apply_fitted_camera}
exec(compile(source,str(CORE),'exec'),ns)
record=ns['render_variant'](variant)
assert record['model_sha256']==model_hash==sha(model)
for view in record['renders']:
    view['camera_xyz']=fit['camera_xyz'];view['target_xyz']=[a+b for a,b in zip(fit['camera_xyz'],fit['camera_forward'])]
    view['camera_right']=fit['camera_right'];view['camera_up']=fit['camera_up'];view['lens_mm']=fit['lens_mm_for_horizontal_sensor'];view['sensor_fit']='HORIZONTAL';view['sensor_width_mm']=36;view['purpose']='Approximate manual-landmark camera fit; not original lens recovery. Fixed fitted16 camera and hero15 light; candidate62rightwallpierflatfront2trianglesreuseheadwallpaint61. Allgeometrycornerattributesmaterials33imagesunchanged61. Inheritedmaterialname/extrasscope61describesfoundingheadsubset;62receiptandhelperdocumentextensiontorightpier. No newtexture/lighting/geometry orbrightbandrecovery.'
record['projection']=projection
path=final/'manifest-reference62.json';data=json.loads(path.read_text()) if path.exists() else {'records':[]}
records={r['variant']:r for r in data['records']};records[variant]=record
for row in records.values():
    assert sha(row['model'])==row['model_sha256']
    for view in row['renders']:assert sha(view['path'])==view['sha256']
manifest={'renderer':'Mixar Cycles24; same hero15 lighting, fitted camera only','model_revision':62,'camera_fit':str(FIT),'camera_fit_sha256':sha(FIT),'renderer_source_sha256':sha(CORE),'adapter_sha256':sha(__file__),'records':[records[v] for v in ('video_conservado','video_envelhecido') if v in records]}
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('REFERENCE_CAMERA62_OK',variant,projection['analytic_native_max_abs_error_pixels'],flush=True)
