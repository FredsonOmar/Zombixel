"""Verify diagnosis59 against unchanged canonical58 and full-geometry ray helper."""
import copy,datetime,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-59'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_schema(r):
    x0,y0,x1,y1=r['crop_pixels'];assert sum(r['first_hit_pixel_counts'].values())==(x1-x0)*(y1-y0)
    assert r['full_triangle_count']==112002 and 0<r['candidate_triangle_count']<r['full_triangle_count']
    assert r['leaf_triangles']==28 and len(r['full_geometry_controls'])==6
    assert all(g['vertical_gap_authoral_units']>0 for g in r['canopy_to_leaf_top_gaps'])
    assert all(sha(p)==h for p,h in r['preserved_hashes'].items())
def main():
    target=OUT/'validation-entry59.json';assert not target.exists();r=json.loads((OUT/'entry-diagnosis59.json').read_text());checks=[]
    def check(label,condition):
        assert condition,label
        checks.append(label)
    verify_schema(r);check('count/frustum/leaf/hashschema',True)
    controls=[]
    for name,edit in [('wrong_pixel_total',lambda x:x['first_hit_pixel_counts'].__setitem__('canopy_underside',x['first_hit_pixel_counts']['canopy_underside']+1)),('negative_gap',lambda x:x['canopy_to_leaf_top_gaps'][0].__setitem__('vertical_gap_authoral_units',-.1)),('changed_model_hash',lambda x:x['preserved_hashes'].__setitem__(r['model'],'0'*64))]:
        bad=copy.deepcopy(r);edit(bad)
        try:verify_schema(bad)
        except AssertionError:controls.append({'name':name,'rejected':True})
        else:raise AssertionError('Mutation accepted '+name)
    check('three_schema_mutations_rejected',len(controls)==3)
    sys.path.insert(0,str(Path(__file__).parent));import test_video as h
    a=h.Audit(Path(r['model']));audit=a.run();check('real_GLB_resource_audit',not audit['errors']);check('triangle_total',a.stats['triangles']==r['full_triangle_count'])
    allgeom=h.geometry(a,{m['name'] for m in a.doc['meshes']});check('full_geometry_helper_total',len(allgeom)==112002)
    fit=json.loads(Path(r['camera']).read_text());cw=np.array(fit['camera_xyz']);origin=cw[[0,2,1]]*np.array([1,1,-1]);f=fit['focal_pixels'];cx,cy=fit['principal_point'];errs=[]
    for row in r['full_geometry_controls']:
        px,py=row['pixel'];dw=np.array(fit['camera_forward'])+(px-cx)/f*np.array(fit['camera_right'])-(py-cy)/f*np.array(fit['camera_up']);di=dw[[0,2,1]]*np.array([1,1,-1]);di/=np.linalg.norm(di)
        hits=h.ray(origin,di,allgeom);check('full_scalar_ray_'+row['tag'],bool(hits));point=origin+hits[0]*di;error=float(np.max(abs(point-row['point_gltf'])));errs.append(error);check('full_scalar_point_'+row['tag'],error<2e-6)
    concrete=h.geometry(a,{'exposed_concrete'});gaps=[]
    for row in r['canopy_to_leaf_top_gaps']:
        x,y,z=row['leaf_top_point_gltf'];hits=h.ray((x,y+1e-5,z),(0,1,0),concrete);assert hits
        actual=hits[0]+1e-5;gaps.append(actual);assert abs(actual-row['vertical_gap_authoral_units'])<2e-6
    check('all_leaf_top_gaps_retraced_upward_in_real_concrete',len(gaps)==len(r['canopy_to_leaf_top_gaps']))
    b=r['board'];check('board_hash',sha(b['path'])==b['sha256'])
    with Image.open(b['path']) as im:im.load();check('board_decoded_dimensions',list(im.size)==b['dimensions'])
    check('no_new_GLB59',not list(OUT.rglob('*.glb')));check('no_publication59',not (OUT/'final-review-59.json').exists());stop=Path('C:/Projects/regression-automation/state/STOP');check('central_STOP_hash_preserved',stop.exists() and sha(stop)==r['preserved_hashes'][str(stop)])
    prior=json.loads((OUT.parent/'review-58/final-review-58.json').read_text());check('both_canonical58_readback',all(sha(x['model'])==x['model_sha256'] for x in prior['records']));verify_schema(r)
    result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'passeddiagnosticchecks, notmodelorappearanceacceptance','checks_passed':len(checks),'checks':checks,'schema_mutation_controls':controls,'preserved_hash_count':len(r['preserved_hashes']),'full_geometry_scalar_ray_controls':len(errs),'maximum_point_error':max(errs),'roof_gap_rays':len(gaps),'roof_gap_range': [min(gaps),max(gaps)],'report_sha256':sha(OUT/'entry-diagnosis59.json'),'verifier_sha256':sha(__file__),'helper_sha256':sha(Path(h.__file__)),'limits':['Scalarhelperusesdifferentcodebutstillraytriangleintersection, notrendereroptics.','Sixfullraycontrols donotprovealleachpixelindependently.','Noreferencemetricfit, notentirebuildingmatch, noGodot/gameplay/runtime/catalog.']}
    with target.open('x',encoding='utf-8') as fp:json.dump(result,fp,indent=2)
    print('VALIDATION59_OK',len(checks),'diagnosticchecks',len(controls),'mutationcontrols',len(errs),'scalarfullrays',len(gaps),'roofrays',len(r['preserved_hashes']),'preservedhashes')
if __name__=='__main__':main()
