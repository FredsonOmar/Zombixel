"""Verify real sunlight-colour diagnostic76 and frozen model75 inputs.
No geometry or material reconstruction; pixel codes are not radiance/lux.
"""
from pathlib import Path
import copy
import hashlib
import json
import runpy
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'light-chroma76'
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rgb(path):
    with Image.open(path) as image:
        image.load()
        assert image.size==(1536,1024)
        return np.asarray(image.convert('RGB'))


def verify_cases(before,after):
    assert before['light76_case']=='baseline' and after['light76_case']=='warm_sun'
    assert before['record']['model_sha256']==after['record']['model_sha256']
    assert before['native_pixels']==after['native_pixels']
    for key in ('matrix_world','angle'):
        assert before['sun_state'][key]==after['sun_state'][key]
    for key in ('world_strength','exposure','samples','camera70_fit_sha256','core_sha256'):
        assert before[key]==after[key]
    assert np.allclose(before['sun_state']['colour_linear_rgb'],(1,1,1),rtol=0,atol=1e-6)
    assert np.allclose(after['sun_state']['colour_linear_rgb'],(1,.86,.70),rtol=0,atol=1e-6)
    for record in (before,after):
        sun=record['sun_state']
        total=sum(a*b for a,b in zip(sun['colour_linear_rgb'],(.2126,.7152,.0722)))*sun['energy']
        assert abs(total-1)<1e-6
        assert abs(total-sun['weighted_rgb_sum'])<1e-8


def main():
    claim=json.loads((OUT/'claim.json').read_text())
    before=json.loads((OUT/'baseline/manifest.json').read_text())
    after=json.loads((OUT/'warm_sun/manifest.json').read_text())
    verify_cases(before,after)
    rejected=[]
    for kind in ('model_hash','camera_pixels','sun_colour'):
        broken=copy.deepcopy(after)
        if kind=='model_hash':broken['record']['model_sha256']='invalid'
        elif kind=='camera_pixels':broken['native_pixels'][0][0]+=1
        else:broken['sun_state']['colour_linear_rgb'][1]=.5
        try:verify_cases(before,broken)
        except AssertionError:rejected.append(kind)
        else:raise AssertionError('Negative control accepted: '+kind)
    assert len(rejected)==3
    for row in claim['models']:
        assert sha(row['path'])==row['sha256']
    for relative,row in claim['frozen_inputs'].items():
        assert sha(ROOT/relative)==row['sha256']==sha(row['snapshot']),relative
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
    for row in canonical['records']:assert sha(row['model'])==row['model_sha256']
    for path,digest in canonical['protected_models'].items():assert sha(path)==digest
    images=[]
    for record in (before,after):
        assert len(record['record']['renders'])==1
        view=record['record']['renders'][0]
        assert sha(view['path'])==view['sha256']
        images.append(rgb(view['path']))
    previous=json.loads((BASE/'roof-finish75/capture/manifest.json').read_text())
    original=rgb(previous['record']['renders'][0]['path'])
    assert np.array_equal(original,images[0]),'New control must reproduce previous75 RGB exactly'
    delta=images[1].astype(np.int16)-images[0].astype(np.int16)
    helpers=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='light76_geometry')
    audit=helpers['h'].Audit(Path(after['record']['model']))
    result=audit.run()
    assert not result['errors']
    top=helpers['h'].geometry(audit,{'primary_canopy_top_finish75'})
    assert len(top)==4
    fit=json.loads((BASE/'camera-study70/camera70.json').read_text())
    origin=np.array(fit['camera_xyz']);right=np.array(fit['camera_right']);up=np.array(fit['camera_up']);forward=np.array(fit['camera_forward']);focal=fit['lens_mm']/36*1536
    samples=[]
    for x,z in ((6.3,5.0),(7.1,5.25),(8.3,5.0),(7.5,5.65),(8.8,5.5)):
        hit=helpers['h'].ray((x,4,z),(0,-1,0),top)
        assert hit
        y=4-hit[0]
        world=np.array((x,-z,y));d=world-origin;depth=d@forward;assert depth>0
        px=int(round(768+focal*(d@right)/depth));py=int(round(512-focal*(d@up)/depth))
        assert 1<=px<1535 and 1<=py<1023
        medians=[np.median(im[py-1:py+2,px-1:px+2].reshape(-1,3),axis=0).astype(int).tolist() for im in images]
        samples.append({'builder_xyz':[x,y,z],'pixel':[px,py],'baseline_rgb8':medians[0],'warm_sun_rgb8':medians[1]})
    report={'status':'verified light-only diagnostic, not appearance approval','model_sha256':after['record']['model_sha256'],
            'baseline_RGB_pixel_exact_previous75':True,'whole_image_max_abs_rgb8_delta':int(abs(delta).max()),
            'whole_image_changed_pixel_count':int(np.any(delta!=0,axis=2).sum()),'roof_samples_actual4triangles':samples,
            'negative_controls_rejected':rejected,'frozen_inputs_verified':len(claim['frozen_inputs']),
            'models75_and_canonical64_and14others_preserved':True,'STOP_preserved':True,
            'actual_sun_states':{'baseline':before['sun_state'],'warm_sun':after['sun_state']},
            'metadata_limit':'Inherited lighting string in case manifests describes baseline recipe only; explicit sun_state and this report define actual trial energy/colour. No accepted historical receipt rewritten.',
            'limits':['RGB8 output and weightedRGBsum are not radiance, lux or measured real illumination.','Five roof samples are finite image observations, not global material matching or inference of the real lighting.','Material and geometry75 unchanged; do not claim a material correction from presentation alone.'],
            'sources':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in (Path(__file__),Path(__file__).with_name('render_light76.py'))}}
    target=OUT/'validation76.json';assert not target.exists()
    target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('LIGHT76_VERIFIED',report['whole_image_max_abs_rgb8_delta'],report['whole_image_changed_pixel_count'],samples,flush=True)


if __name__=='__main__':main()
