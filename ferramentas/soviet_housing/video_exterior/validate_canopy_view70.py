"""Verify camera-only study70, source preservation and real render binding."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import math
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'camera-study70'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify_fit(fit):
    spec=importlib.util.spec_from_file_location('camera70_math',Path(__file__).with_name('fit_canopy_view70.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    right=np.array(fit['camera_right']);up=np.array(fit['camera_up']);forward=np.array(fit['camera_forward'])
    basis=np.array((right,up,forward))
    assert np.allclose(basis@basis.T,np.eye(3),atol=1e-10,rtol=0)
    delta=np.array(fit['landmarks_blender_xyz'])-np.array(fit['camera_xyz'])
    depth=delta@forward
    assert min(depth)>.1
    f=fit['lens_mm']/36*1536
    pixels=np.column_stack((768+f*(delta@right)/depth,512-f*(delta@up)/depth))
    assert np.max(np.abs(pixels-np.array(fit['fitted_pixels'])))<1e-7
    rms=float(np.sqrt(np.mean(np.sum((pixels-np.array(fit['manual_pixels']))**2,axis=1))))
    assert rms<8 and abs(rms-fit['fitting_point_rms_pixels'])<1e-7
    p=module.solve()
    assert np.max(np.abs(module.projection(p)-pixels))<1e-7
    return rms


def main():
    fit=json.loads((OUT/'camera70.json').read_text())
    rms=verify_fit(fit)
    mutations=[]
    for field in ('camera_xyz','lens_mm','fitted_pixels'):
        trial=copy.deepcopy(fit)
        if field=='camera_xyz':trial[field][0]+=.2
        elif field=='lens_mm':trial[field]*=1.05
        else:trial[field][0][0]+=8
        try:verify_fit(trial)
        except AssertionError:mutations.append(field)
        else:raise AssertionError('Mutation accepted: '+field)
    assert len(mutations)==3
    assert sha(fit['model']['path'])==fit['model']['sha256']
    assert sha(fit['reference'])==fit['reference_sha256']
    manifest=json.loads((OUT/'capture/manifest.json').read_text())
    record=manifest['record']
    assert record['model_sha256']==fit['model']['sha256']
    assert len(record['renders'])==1
    assert manifest['projection_parity_max_abs_pixels']<.03
    for view in record['renders']:
        assert sha(view['path'])==view['sha256']
        with Image.open(view['path']) as im:
            im.load();assert im.size==(1536,1024)
            assert max(im.convert('RGB').getextrema()[0])-min(im.convert('RGB').getextrema()[0])>0
    old=json.loads((BASE/'separate-profiles69/delivery69.json').read_text())
    for row in old['models']:assert sha(row['path'])==row['sha256']
    for rel,digest in old['source_hashes'].items():assert sha(ROOT/rel)==digest
    canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
    for row in canonical['records']:assert sha(row['model'])==row['model_sha256']
    for path,digest in canonical['protected_models'].items():assert sha(path)==digest
    assert sha('C:/Projects/regression-automation/state/STOP')==fit['STOP_sha256']
    report={'status':'verified camera-only diagnostic, not geometry or aesthetics approval','same_point_rms_pixels':rms,'native_projection_max_abs_pixels':manifest['projection_parity_max_abs_pixels'],'mutations_rejected':mutations,'model_sha256':fit['model']['sha256'],'models_and69_sources_preserved':True,'protected_models_verified':len(canonical['protected_models']),'STOP_preserved':True,'fit_bounds_hit':fit['bounds_hit'],'captures':record['renders'],'sources':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),Path(__file__).with_name('fit_canopy_view70.py'),Path(__file__).with_name('render_canopy_view70.py')]}}
    path=OUT/'validation70.json';assert not path.exists()
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('CAMERA70_VERIFIED',rms,manifest['projection_parity_max_abs_pixels'],'negative_controls',len(mutations),flush=True)


if __name__=='__main__':main()
