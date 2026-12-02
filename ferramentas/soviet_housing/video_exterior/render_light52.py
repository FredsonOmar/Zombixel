"""Two isolated direction-only captures of canonical51, never a model revision."""
import array,datetime,hashlib,json,math,os
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-52'
CORE=ROOT/'ferramentas/soviet_housing/render.py';FIT=PARENT/'review-16/camera-fit16-constrained.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
case=os.environ.get('LIGHT52_CASE','');assert case in ('baseline','grazing4')
claim=json.loads((OUT/'production-claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
for p,h in claim['preserved_hashes'].items():assert sha(p)==h,p
for p,h in claim['scripts'].items():assert sha(p)==h,p
final=OUT/case
if final.exists():raise RuntimeError('Fresh light-case destination already exists')
assert sha(claim['model'])==claim['model_sha256']
fit=json.loads(FIT.read_text());baseline=json.loads((PARENT/'review-51/final-unlit/manifest.json').read_text())
prior=json.loads((PARENT/'review-51/final-unlit/manifest-reference51.json').read_text())
assert prior['camera_fit_sha256']==sha(FIT)
source=CORE.read_text().split("if __name__=='__main__':")[0]
def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)
replace("OUT = ROOT / 'output/soviet-housing-low'",'OUT = Path(%r)'%str(final))
replace("path = ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_' + variant + '.glb')",'path = Path(%r)'%claim['model'])
replace('scene.cycles.samples = 48','scene.cycles.samples = 24')
replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 576')
replace('scene.render.resolution_y = 820','scene.render.resolution_y = 1024')
replace('    width, depth, height = hi - lo','    lo, hi = BASE_LO.copy(), BASE_HI.copy()\n    center = (lo + hi) / 2\n    width, depth, height = hi - lo')
start=source.index('    for label, direction, scale in (');end=source.index('        selected_views=',start)
source=source[:start]+"    for label,direction,scale in (('reference_fit',Vector((0,-1,.1)),18.),):\n"+source[end:]
replace('        camera_data.ortho_scale = scale','        camera_data.ortho_scale = scale\n        configure(scene,camera,sun,sun_data,background,meshes)')
for key in ('HOUSING_VIEWS','HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):os.environ.pop(key,None)
observed={}
def geometry_digest(meshes):
    digest=hashlib.sha256()
    for obj in sorted(meshes,key=lambda o:o.name):
        digest.update(obj.name.encode());digest.update(array.array('d',[v for row in obj.matrix_world for v in row]).tobytes())
        digest.update(array.array('f',[c for v in obj.data.vertices for c in v.co]).tobytes())
        digest.update(array.array('I',[i for p in obj.data.polygons for i in p.vertices]).tobytes())
    return digest.hexdigest()
def configure(scene,camera,sun,sun_data,background,meshes):
    before=geometry_digest(meshes)
    sun_data.energy=1.;sun_data.angle=.20;background.inputs['Strength'].default_value=.25
    right=Vector(fit['camera_right']);up=Vector(fit['camera_up']);back=-Vector(fit['camera_forward'])
    rotation=Matrix((right,up,back)).transposed().to_4x4();rotation.translation=Vector(fit['camera_xyz'])
    camera.matrix_world=rotation;camera.data.sensor_fit='HORIZONTAL';camera.data.sensor_width=36;camera.data.lens=fit['lens_mm_for_horizontal_sensor'];camera.data.shift_x=0;camera.data.shift_y=0
    bpy.context.view_layer.update()
    baseline_ray=(sun.rotation_euler.to_matrix()@Vector((0,0,-1))).normalized()
    if case=='grazing4':
        tolight=Vector((0,-math.cos(math.radians(4)),math.sin(math.radians(4))))
        sun.rotation_euler=(-tolight).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();actual_ray=(sun.rotation_euler.to_matrix()@Vector((0,0,-1))).normalized();tolight=-actual_ray
    pixels=[]
    for xyz in fit['world_blender_xyz']:
        p=world_to_camera_view(scene,camera,Vector(xyz));pixels.append([p.x*576,(1-p.y)*1024])
    parity=max(abs(a-b) for p,q in zip(pixels,fit['fitted_projected_pixels']) for a,b in zip(p,q));assert parity<.002
    # Independent nominal underside normal for roof50: world Z rises toward -Y.
    n=Vector((0,-.27/2.01,-1)).normalized();central_incidence=n.dot(tolight)
    assert (central_incidence>0) if case=='grazing4' else (central_incidence<0)
    after=geometry_digest(meshes);assert before==after
    observed.update({'geometry_digest_before':before,'geometry_digest_after':after,'sun_baseline_propagation':list(baseline_ray),'sun_actual_propagation':list(actual_ray),'sun_elevation_degrees':math.degrees(math.asin(tolight.z)),'nominal_main_underside_normal_world':list(n),'central_sun_underside_incidence_dot':central_incidence,'sun_energy':sun_data.energy,'sun_angle_radians':sun_data.angle,'world_strength':background.inputs['Strength'].default_value,'sky_type':next(n.sky_type for n in scene.world.node_tree.nodes if n.type=='TEX_SKY'),'sky_elevation_degrees':33,'sky_rotation_degrees':125,'view_transform':scene.view_settings.view_transform,'exposure':scene.view_settings.exposure,'camera_projection_max_error_pixels':parity,'camera_world_matrix':[list(row) for row in camera.matrix_world],'lens':camera.data.lens,'samples':scene.cycles.samples})
ns={'__file__':str(CORE),'__name__':'light52_diagnostic_render','BASE_LO':Vector(baseline['baseline_bounds'][0]),'BASE_HI':Vector(baseline['baseline_bounds'][1]),'configure':configure}
exec(compile(source,str(CORE),'exec'),ns)
record=ns['render_variant']('video_envelhecido');assert record['model_sha256']==claim['model_sha256'];assert len(record['renders'])==1
for p,h in claim['preserved_hashes'].items():assert sha(p)==h,p
for p,h in claim['scripts'].items():assert sha(p)==h,p
report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'captured diagnostic, not promoted','case':case,'canonical_revision':51,'record':record,'observed':observed,'claim_sha256':sha(OUT/'production-claim.json'),'script_sha256':sha(__file__),'core_sha256':sha(CORE),'camera_fit_sha256':sha(FIT),'limits':claim['limits']}
with (final/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
print('LIGHT52_CASE_OK',case,json.dumps(observed),flush=True)
