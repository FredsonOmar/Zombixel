"""Validate controlled ground63 comparison, not gameplay or model acceptance."""
import copy,datetime,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-63'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    target=OUT/'validation-ground63.json';assert not target.exists()
    claim=json.loads((OUT/'production-claim.json').read_text());base=json.loads((OUT/'baseline/manifest.json').read_text());trial=json.loads((OUT/'pale_ground/manifest.json').read_text());boards=json.loads((OUT/'boards-ground63.json').read_text());checks=[]
    def check(name,ok):
        assert ok,name
        checks.append(name)
    def frozen(report):return report['observed']['geometry_digest_before']==report['observed']['geometry_digest_after'] and report['observed']['model_materials_digest_before']==report['observed']['model_materials_digest_after']
    check('both_model_paths_and_hashes_bind_exact62',all(r['record']['model']==claim['model'] and r['record']['model_sha256']==sha(claim['model'])==claim['model_sha256'] for r in (base,trial)))
    check('all467_frozen_input_hashes',len(claim['preserved_hashes'])==467 and all(sha(p)==h for p,h in claim['preserved_hashes'].items()))
    check('frozen_capture_scripts',all(sha(p)==h for p,h in claim['scripts'].items()))
    check('model_geometry_and_materials_frozen_in_both',frozen(base) and frozen(trial))
    ob,ot=base['observed'],trial['observed'];check('same_imported_geometry_between_cases',ob['geometry_digest_before']==ot['geometry_digest_before']);check('same_imported_materials_between_cases',ob['model_materials_digest_before']==ot['model_materials_digest_before']);check('ground_mesh_geometry_same',ob['ground_geometry_digest']==ot['ground_geometry_digest'])
    fixed=('ground_old_base_color','ground_roughness','ground_bump_strength','ground_bump_distance','sun_propagation','sun_energy','sun_angle_radians','world_strength','view_transform','exposure','camera_matrix','lens','samples','diffuse_bounces','max_bounces','lights')
    check('camera_sun_radiometry_ground_bump_fixed',all(ob[k]==ot[k] for k in fixed));check('actual_multibounce_pathtracing',ob['diffuse_bounces']>0 and ob['max_bounces']>=ob['diffuse_bounces']);check('no_extra_lights',len(ob['lights'])==1 and ob['lights'][0]['type']=='SUN')
    check('ground_baseline_factor',np.max(abs(np.array(ob['ground_actual_base_color'])-[.13,.125,.11,1]))<1e-6);check('ground_trial_factor',np.max(abs(np.array(ot['ground_actual_base_color'])-[.50,.48,.43,1]))<1e-6)
    check('projection_parity_both',max(ob['camera_projection_max_error_pixels'],ot['camera_projection_max_error_pixels'])<.002);check('core_camera_scripts_same',base['core_sha256']==trial['core_sha256']==sha(ROOT/'ferramentas/soviet_housing/render.py') and base['camera_fit_sha256']==trial['camera_fit_sha256']==sha(OUT.parent/'review-16/camera-fit16-constrained.json'))
    arrays=[];images=[]
    for report in (base,trial):
        v=report['record']['renders'][0];check('render_hash_'+report['case'],sha(v['path'])==v['sha256'])
        with Image.open(v['path']) as im:im.load();check('dimensions_'+report['case'],im.size==(576,1024));arrays.append(np.array(im.convert('RGB')).astype(np.int16))
        images.append({'path':v['path'],'sha256':v['sha256']})
    with Image.open(boards['control']['prior62']) as im:im.load();old=np.array(im.convert('RGB')).astype(np.int16)
    check('prior62_render_hash',sha(boards['control']['prior62'])==boards['control']['prior_sha256']);check('new_control_RGB_pixel_exact62',np.array_equal(arrays[0],old))
    # Mutation controls exercise preservation and exact-control rejection.
    bad=copy.deepcopy(base);bad['observed']['geometry_digest_after']='mutation';check('geometry_mutation_rejected',not frozen(bad));bad=copy.deepcopy(base);bad['observed']['model_materials_digest_after']='mutation';check('model_material_mutation_rejected',not frozen(bad));badpx=old.copy();badpx[0,0,0]^=1;check('one_pixel_control_mutation_rejected',not np.array_equal(arrays[0],badpx))
    delta=arrays[1]-arrays[0];weights=np.array([.2126,.7152,.0722]);roi=(270,584,350,600);x0,y0,x1,y1=roi;roi_values=[float((arr[y0:y1,x0:x1]@weights).mean()) for arr in arrays]
    check('trial_has_nonzero_pixels',np.any(delta))
    # Actual underside positions and first-hit rays prevent using a wall/roof-top
    # sample as evidence about the underside. Not a whole-image optical solver.
    sys.path.insert(0,str(Path(__file__).parent));import test_video as h
    from diagnose_stack37 import projection
    a=h.Audit(Path(claim['model']));resource=a.run();check('actual_model_resource_audit',not resource['errors']);fit=json.loads((OUT.parent/'review-16/camera-fit16-constrained.json').read_text());geometry=h.geometry(a,{m['name'] for m in a.doc['meshes']});check('full_geometry_triangle_count',len(geometry)==112002)
    cw=np.array(fit['camera_xyz']);origin=cw[[0,2,1]]*np.array([1,1,-1]);samples=[]
    for x,z in ((6.9,5.2),(7.5,5.2),(8.2,5.2),(6.9,5.8),(7.5,5.8),(8.2,5.8)):
        y=3.02+.27*(z-4.05)/2.01;p=np.array([x,y,z]);direction=p-origin;distance=np.linalg.norm(direction);direction/=distance;hits=h.ray(origin,direction,geometry)
        if not hits or abs(hits[0]-distance)>2e-5:continue
        world=p[[0,2,1]]*np.array([1,-1,1]);pixel=projection(world[None,:],fit)[0];px,py=np.floor(pixel).astype(int)
        if not(0<=px<576 and 0<=py<1024):continue
        values=[float(arr[py,px]@weights) for arr in arrays];samples.append({'gltf_point':p.tolist(),'pixel':[int(px),int(py)],'camera_ray_first_hit_error':float(abs(hits[0]-distance)),'baseline_code_luma':values[0],'trial_code_luma':values[1]})
    check('visible_underside_samples_verified_by_full_rays',len(samples)>=3)
    for name,b in boards['boards'].items():
        check('board_hash_'+name,sha(b['path'])==b['sha256'])
        with Image.open(b['path']) as im:im.load();check('board_dimensions_'+name,list(im.size)==b['dimensions'])
        images.append({'path':b['path'],'sha256':b['sha256']})
    check('no_new_GLB_or_publication',not list(OUT.rglob('*.glb')) and not (OUT/'final-review-63.json').exists());check('STOP_unchanged',Path('C:/Projects/regression-automation/state/STOP').exists() and all(sha(p)==v for p,v in claim['preserved_hashes'].items() if p.endswith('STOP')))
    result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'controlleddiagnosticpassed; no modelorpresentationpromotion','checks_passed':len(checks),'checks':checks,'mutations_rejected':3,'preserved_hash_count':len(claim['preserved_hashes']),'new_baseline_control_RGB_exact62':True,'trial_difference':{'changed_pixels':int(np.any(delta,axis=2).sum()),'maximum_channel_delta':int(abs(delta).max()),'mean_absolute_channel_delta':float(abs(delta).mean())},'illustrative_roi':{'pixels':list(roi),'baseline_code_luma':roi_values[0],'trial_code_luma':roi_values[1],'limits':'Approximatecropincludesmultiplepotentialsurfaces; notphysicalradiance/referenceerror. Undersidesamplesbelowseparatelyraychecked.'},'actual_underside_samples':samples,'images':images,'verifier_sha256':sha(__file__),'helper_sha256':sha(Path(h.__file__)),'limits':claim['limits']+['8bitRec709weightedcodevaluesafterAgX, notlinearenergymeasurements.','Attributestoisolatedgroundchangeunderfixedrenderer, notproofthatrealgroundcausedreferencebrightness.','Sixnominalpointsattempted; occludedonesexcludedexplicitly, nofullcoverageclaim.']}
    with target.open('x',encoding='utf-8') as fp:json.dump(result,fp,indent=2)
    print('GROUND63_VALIDATED',len(checks),'checks','3mutations',len(samples),'visibleundersidesamples',len(images),'images');print(json.dumps({'roi':roi_values,'visible_samples':samples,'delta':result['trial_difference']}))
if __name__=='__main__':main()
