"""Validate direction-only diagnosis52, separately from gameplay/resource suites."""
import datetime,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-52'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    target=OUT/'validation-light52.json'
    if target.exists():raise RuntimeError('Immutable diagnostic validation exists')
    claim=json.loads((OUT/'production-claim.json').read_text());base=json.loads((OUT/'baseline/manifest.json').read_text());trial=json.loads((OUT/'grazing4/manifest.json').read_text());boards=json.loads((OUT/'boards-light52.json').read_text())
    checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    check('canonical51_exact_model_binding',base['record']['model']==trial['record']['model']==claim['model'] and base['record']['model_sha256']==trial['record']['model_sha256']==sha(claim['model']))
    check('all_frozen_inputs_unchanged',all(sha(p)==h for p,h in claim['preserved_hashes'].items()))
    check('capture_scripts_unchanged',all(sha(p)==h for p,h in claim['scripts'].items()))
    check('same_core_and_fitted_camera_receipts',base['core_sha256']==trial['core_sha256']==sha(ROOT/'ferramentas/soviet_housing/render.py') and base['camera_fit_sha256']==trial['camera_fit_sha256']==sha(PARENT/'review-16/camera-fit16-constrained.json'))
    ob=base['observed'];ot=trial['observed']
    check('camera_matrices_and_lens_exact',ob['camera_world_matrix']==ot['camera_world_matrix'] and ob['lens']==ot['lens'])
    check('native_projection_parity',ob['camera_projection_max_error_pixels']<.002 and ot['camera_projection_max_error_pixels']<.002)
    fixed=('sun_energy','sun_angle_radians','world_strength','sky_type','sky_elevation_degrees','sky_rotation_degrees','view_transform','exposure','samples')
    check('radiometry_sky_color_sampling_fixed',all(ob[k]==ot[k] for k in fixed))
    check('geometry_digest_exact_before_after_and_between_cases',len({ob['geometry_digest_before'],ob['geometry_digest_after'],ot['geometry_digest_before'],ot['geometry_digest_after']})==1)
    angle=math.degrees(math.acos(np.clip(np.dot(ob['sun_actual_propagation'],ot['sun_actual_propagation']),-1,1)))
    check('sun_direction_actually_changes',angle>40 and abs(ot['sun_elevation_degrees']-4)<.001)
    images=[];raw=[]
    for report in (base,trial):
        row=report['record']['renders'][0];check('fresh_image_hash_'+report['case'],sha(row['path'])==row['sha256'])
        with Image.open(row['path']) as im:im.load();check('image_dimensions_'+report['case'],im.size==(576,1024));raw.append(np.asarray(im.convert('RGB')).astype(np.int16))
        images.append({'path':row['path'],'sha256':row['sha256']})
    with Image.open(boards['control_against51']['old_render']) as im:im.load();prior=np.asarray(im.convert('RGB')).astype(np.int16)
    check('new_baseline_pixels_exact51_prior',np.array_equal(raw[0],prior))
    sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'));from validate import Audit
    a=Audit(Path(claim['model']));resource=a.run();check('actual_model_resource_errors_zero',not resource['errors'])
    normals=[]
    for mesh in a.doc['meshes']:
        for prim in mesh['primitives']:
            if a.doc['materials'][prim['material']]['name']!='exposed_concrete':continue
            ps=np.array(a.accessor(prim['attributes']['POSITION'])[1]);ids=np.array(a.accessor(prim['indices'])[1]).ravel().reshape(-1,3)
            for tri in ps[ids]:
                if not (np.all(tri[:,0]>=6.59999) and np.all(tri[:,0]<=9.09001) and np.all(tri[:,2]>=4.04999) and np.all(tri[:,2]<=6.06001)):continue
                if not np.all(np.abs(tri[:,1]-(3.02+.27*(tri[:,2]-4.05)/2.01))<1e-5):continue
                n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n=n[[0,2,1]]*np.array([1,-1,1]);n/=np.linalg.norm(n);normals.append(n)
    check('two_actual_underside_triangles_match_nominal_normal',len(normals)==2 and all(np.max(np.abs(n-np.array(ob['nominal_main_underside_normal_world'])))<1e-6 for n in normals))
    check('central_incidence_sign_changes_on_actual_geometry',all(np.dot(n,-np.array(ob['sun_actual_propagation']))<0<np.dot(n,-np.array(ot['sun_actual_propagation'])) for n in normals))
    for board in boards['boards'].values():
        check('board_hash_'+Path(board['path']).name,sha(board['path'])==board['sha256'])
        with Image.open(board['path']) as im:im.load();check('board_dimensions_'+Path(board['path']).name,list(im.size)==board['dimensions'])
        images.append({'path':board['path'],'sha256':board['sha256']})
    check('central_STOP_retained',Path('C:/Projects/regression-automation/state/STOP').exists())
    delta=raw[1]-raw[0];region=(270,584,350,600);x0,y0,x1,y1=region
    weights=np.array([.2126,.7152,.0722]);roi=[float((p[y0:y1,x0:x1]@weights).mean()) for p in raw]
    result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'diagnostic assertions passed; not a new model delivery','checks':checks,'check_count':len(checks),'canonical_revision':51,'model_sha256':sha(claim['model']),'preserved_hash_count':len(claim['preserved_hashes']),'direction_separation_degrees':angle,'actual_underside_normals_world':[n.tolist() for n in normals],'new_baseline_control':boards['control_against51'],'trial_vs_baseline_pixels':{'max_absolute_channel_delta':int(np.abs(delta).max()),'mean_absolute_channel_delta':float(np.abs(delta).mean()),'changed_pixel_count':int(np.any(delta!=0,axis=2).sum())},'illustrative_entry_roi':{'bbox':region,'baseline_code_value_luma_mean':roi[0],'trial_code_value_luma_mean':roi[1],'limits':'Rec709-weighted8bitcodevalues in approximatecrop, not physicalradiance/measurement/referenceerror orstatisticalfidelityproof'},'images':images,'script_sha256':sha(__file__),'limits':claim['limits']+['Positivecentralrayincidence isnotproof of unoccluded illumination; finiteangularsun, normalmapsandocclusioninfluenceimage.','Assertions are for controlleddiagnostic, not gameplay tests, new model audit, approval or engine integration.']}
    with target.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    print('LIGHT52_VALIDATION_OK',len(checks),'checks',len(images),'images',len(claim['preserved_hashes']),'preserved hashes')
    print(json.dumps({'direction_separation_degrees':angle,'entry_code_luma':roi,'max_trial_pixel_delta':int(np.abs(delta).max())}))
if __name__=='__main__':main()
