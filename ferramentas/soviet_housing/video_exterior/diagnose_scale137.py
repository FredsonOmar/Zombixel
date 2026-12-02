"""137 preproduction scale diagnosis of existing132/134; no asset generation.
Ranges describe the authored recipe, not physical photo measurements or fidelity.
"""
from pathlib import Path
import hashlib,json,runpy,datetime
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment137';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=OUT/'scale-diagnosis137.json';assert not target.exists();c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));_,records=surface['recipe']();height=np.load(c['source134_height'],allow_pickle=False);assert height.shape==(512,512) and np.isfinite(height).all();coarse=[dict(record_index=i,**records[i]) for i in (2237,2261,2252)];assert all(x['role']=='coarse' for x in coarse)
    source=json.loads(Path(c['source134_delivery']).read_text());grain_rows=json.loads(Path(source['models'][0]['grain_records']).read_text());fine_rows=grain_rows['records'] if isinstance(grain_rows,dict) and 'records' in grain_rows else grain_rows
    fine=[x for x in fine_rows if x['role']=='fine'];medium=[x for x in fine_rows if x['role']=='medium'];assert len(fine)==9000 and len(medium)==1200
    assert source['models'][0]['atlas_bounds']==[8.502,8.566,4.702,4.766];pixel_world=.064/512
    report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'owner':c['owner'],'method':'Read existing recipe/height/records; no source-photo sampling, new RNG, or geometry/render changes.','coarse_records':coarse,'coarse_radius_range_artistic':[min(min(x['radii']) for x in coarse),max(max(x['radii']) for x in coarse)],'coarse_height_parameters_artistic':[x['height'] for x in coarse],'fine134_height_field_min_max':[float(height.min()),float(height.max())],'fine134_height_field_percentiles':{str(q):float(np.percentile(height,q)) for q in (0,5,50,95,100)},'atlas134_pixel_span_artistic':pixel_world,'normal134_fine_radius_range_artistic':[min(min(x['radii_px']) for x in fine)*pixel_world,max(max(x['radii_px']) for x in fine)*pixel_world],'normal134_medium_radius_range_artistic':[min(min(x['radii_px']) for x in medium)*pixel_world,max(max(x['radii_px']) for x in medium)*pixel_world],'positive_field_peak_to_coarse_parameter_ratios':[float(height.max()/x['height']) for x in coarse],'inference_limit':'Recipe scale separation does not prove an intermediate geometry layer is the right correction. Visual critique must distinguish adding grains to unchanged slabs from changing dominant fragment hierarchy. No physical units measured from photo.','source136_rejection':c['source136_delivery'],'sources':c['frozen_inputs'],'generator_sha256':sha(__file__),'asset_produced':False,'building_changed':False,'approval':False}
    with target.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('SCALE137_DIAGNOSIS',json.dumps({k:report[k] for k in ('coarse_radius_range_artistic','coarse_height_parameters_artistic','fine134_height_field_min_max','normal134_fine_radius_range_artistic','normal134_medium_radius_range_artistic','positive_field_peak_to_coarse_parameter_ratios')}),flush=True)


if __name__=='__main__':main()
