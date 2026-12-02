"""Ground-bounce diagnostic on unchanged62: no production-source/model edits."""
import array,datetime,hashlib,json,os
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-63'
CORE=ROOT/'ferramentas/soviet_housing/render.py';FIT=PARENT/'review-16/camera-fit16-constrained.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
case=os.environ.get('GROUND63_CASE','');assert case in ('baseline','pale_ground')
claim=json.loads((OUT/'production-claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
for p,h in claim['preserved_hashes'].items():assert sha(p)==h,p
for p,h in claim['scripts'].items():assert sha(p)==h,p
final=OUT/case;assert not final.exists(),'Fresh capture destination exists'
fit=json.loads(FIT.read_text());baseline=json.loads((PARENT/'review-62/final/manifest.json').read_text());prior=json.loads((PARENT/'review-62/final/manifest-reference62.json').read_text());assert prior['camera_fit_sha256']==sha(FIT)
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
replace('        camera_data.ortho_scale = scale','        camera_data.ortho_scale = scale\n        configure(scene,camera,sun,sun_data,background,meshes,ground)')
for key in ('HOUSING_VIEWS','HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):os.environ.pop(key,None)
observed={}
def geometry_digest(meshes):
    digest=hashlib.sha256()
    for obj in sorted(meshes,key=lambda o:o.name):
        digest.update(obj.name.encode());digest.update(array.array('d',[v for row in obj.matrix_world for v in row]).tobytes())
        digest.update(array.array('f',[c for v in obj.data.vertices for c in v.co]).tobytes())
        digest.update(array.array('I',[i for p in obj.data.polygons for i in p.vertices]).tobytes())
    return digest.hexdigest()
def materials_digest(meshes):
    values=[]
    for obj in sorted(meshes,key=lambda o:o.name):
        for slot in obj.material_slots:
            mat=slot.material;nodes=[]
            if mat and mat.use_nodes:
                for node in mat.node_tree.nodes:
                    sockets=[]
                    for s in node.inputs:
                        if hasattr(s,'default_value'):
                            v=s.default_value
                            try:v=list(v)
                            except TypeError:
                                if not isinstance(v,(int,float,str,bool)):v=str(v)
                            sockets.append((s.name,v))
                    nodes.append({'type':node.bl_idname,'name':node.name,'image':node.image.name if hasattr(node,'image') and node.image else None,'inputs':sockets})
            values.append({'object':obj.name,'material':mat.name if mat else None,'nodes':nodes})
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()
def configure(scene,camera,sun,sun_data,background,meshes,ground):
    geom_before=geometry_digest(meshes);mats_before=materials_digest(meshes)
    sun_data.energy=1.;sun_data.angle=.20;background.inputs['Strength'].default_value=.25
    right=Vector(fit['camera_right']);up=Vector(fit['camera_up']);back=-Vector(fit['camera_forward'])
    matrix=Matrix((right,up,back)).transposed().to_4x4();matrix.translation=Vector(fit['camera_xyz']);camera.matrix_world=matrix
    camera.data.sensor_fit='HORIZONTAL';camera.data.sensor_width=36;camera.data.lens=fit['lens_mm_for_horizontal_sensor'];camera.data.shift_x=0;camera.data.shift_y=0
    ground_mat=ground.data.materials[0];shader=ground_mat.node_tree.nodes.get('Principled BSDF');old=list(shader.inputs['Base Color'].default_value)
    assert all(abs(a-b)<1e-6 for a,b in zip(old,(.13,.125,.11,1)))
    if case=='pale_ground':shader.inputs['Base Color'].default_value=(.50,.48,.43,1)
    bpy.context.view_layer.update();ray=(sun.rotation_euler.to_matrix()@Vector((0,0,-1))).normalized();pixels=[]
    for xyz in fit['world_blender_xyz']:
        p=world_to_camera_view(scene,camera,Vector(xyz));pixels.append([p.x*576,(1-p.y)*1024])
    parity=max(abs(a-b) for p,q in zip(pixels,fit['fitted_projected_pixels']) for a,b in zip(p,q));assert parity<.002
    geom_after=geometry_digest(meshes);mats_after=materials_digest(meshes);assert geom_before==geom_after and mats_before==mats_after
    observed.update({'geometry_digest_before':geom_before,'geometry_digest_after':geom_after,'model_materials_digest_before':mats_before,'model_materials_digest_after':mats_after,'ground_geometry_digest':geometry_digest([ground]),'ground_old_base_color':old,'ground_actual_base_color':list(shader.inputs['Base Color'].default_value),'ground_roughness':shader.inputs['Roughness'].default_value,'ground_bump_strength':ground_mat.node_tree.nodes.get('Bump').inputs['Strength'].default_value,'ground_bump_distance':ground_mat.node_tree.nodes.get('Bump').inputs['Distance'].default_value,'sun_propagation':list(ray),'sun_energy':sun_data.energy,'sun_angle_radians':sun_data.angle,'world_strength':background.inputs['Strength'].default_value,'view_transform':scene.view_settings.view_transform,'exposure':scene.view_settings.exposure,'camera_matrix':[list(row) for row in camera.matrix_world],'lens':camera.data.lens,'samples':scene.cycles.samples,'diffuse_bounces':scene.cycles.diffuse_bounces,'max_bounces':scene.cycles.max_bounces,'camera_projection_max_error_pixels':parity,'lights':[{'name':o.name,'type':o.data.type,'energy':o.data.energy} for o in scene.objects if o.type=='LIGHT']})
ns={'__file__':str(CORE),'__name__':'ground63_diagnostic','BASE_LO':Vector(baseline['baseline_bounds'][0]),'BASE_HI':Vector(baseline['baseline_bounds'][1]),'configure':configure}
exec(compile(source,str(CORE),'exec'),ns)
record=ns['render_variant']('video_envelhecido');assert record['model_sha256']==claim['model_sha256'] and len(record['renders'])==1
for p,h in claim['preserved_hashes'].items():assert sha(p)==h,p
for p,h in claim['scripts'].items():assert sha(p)==h,p
report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'captureddiagnosticnotpromoted','case':case,'canonical_revision':62,'record':record,'observed':observed,'claim_sha256':sha(OUT/'production-claim.json'),'script_sha256':sha(__file__),'core_sha256':sha(CORE),'camera_fit_sha256':sha(FIT),'limits':claim['limits']}
with (final/'manifest.json').open('x',encoding='utf-8') as fp:json.dump(report,fp,indent=2)
print('GROUND63_CASE_OK',case,json.dumps(observed),flush=True)
