"""Reconcile the camera-only study; never publish/replace a model."""
import hashlib,json,re
from pathlib import Path
import psutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-16';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    target=OUT/'final-view16.json';assert not target.exists()
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    frozen=json.loads((OUT/'baseline15-hashes.json').read_text());assert len(frozen)==117
    for p,h in frozen.items():assert sha(p)==h,('frozen input changed',p)
    current=json.loads((OUT.parent/'review-15/final-review-15.json').read_text());fit=json.loads((OUT/'camera-fit16-constrained.json').read_text());manifest=json.loads((OUT/'final/manifest.json').read_text());boards=json.loads((OUT/'boards16.json').read_text())
    assert len(current['records'])==len(manifest['records'])==2;assert len(current['protected_models'])==14
    for r in current['records']:assert sha(r['model'])==r['model_sha256']
    assert sha(OUT/'camera-fit16-constrained.json')==manifest['camera_fit_sha256']
    assert sha(ROOT/'ferramentas/soviet_housing/video_exterior/render_view16.py')==manifest['adapter_sha256']
    for p,h in fit['source_hashes'].items():assert sha(ROOT/p)==h
    for p,h in boards['input_hashes'].items():assert sha(ROOT/p)==h
    reviewed=[]
    for r in manifest['records']:
        assert sha(r['model'])==r['model_sha256'];assert len(r['renders'])==1
        assert r['projection']['analytic_native_max_abs_error_pixels']<.002
        for v in r['renders']:
            assert Path(v['path']).resolve().is_relative_to(OUT.resolve());assert sha(v['path'])==v['sha256']
            with Image.open(v['path']) as im:im.load();assert im.size==(576,1024)
            reviewed.append({'path':v['path'],'sha256':v['sha256'],'type':'new GLB15 render','review':'Primary agent inspected exact pixels; framing/material/geometry differences remain; not user approval.'})
    assert len(boards['boards'])==4
    for b in boards['boards'].values():
        assert sha(b['path'])==b['sha256']
        with Image.open(b['path']) as im:im.load();assert list(im.size)==b['dimensions']
        reviewed.append({'path':b['path'],'sha256':b['sha256'],'type':'comparison board','review':'Primary agent inspected exact final board pixels and labels; not user approval.'})
    log=OUT/'test-camera16.log';text=log.read_text();counts=re.findall(r'Ran (\d+) tests? in',text);assert counts==['12'] and re.search(r'^OK$',text,re.M);assert 'FAILED' not in text
    admission=json.loads((OUT/'regression-admission16.json').read_text());assert admission['status']=='blocked' and admission['launched'] is False and admission['stop_present'];assert Path('C:/Projects/regression-automation/state/STOP').exists()
    free=json.loads((OUT/'camera-fit16.json').read_text());archive=OUT/'rejected-underground-fit/fit_camera16.py';assert sha(archive)==free['source_hashes']['ferramentas/soviet_housing/video_exterior/fit_camera16.py'];assert free['camera_xyz'][2]<0
    own=[p.info['pid'] for p in psutil.process_iter(['pid','name','cmdline']) if p.info['name'] in ('mixar.exe','python.exe') and any(str(a).endswith('render_view16.py') for a in p.info['cmdline'] or [])];assert not own
    scripts=('start_view16.py','fit_camera16.py','render_view16.py','boards_view16.py','test_camera16.py','regression_admission16.py','finalize_view16.py')
    sources={str((ROOT/'ferramentas/soviet_housing/video_exterior'/n).relative_to(ROOT)).replace('\\','/'):sha(ROOT/'ferramentas/soviet_housing/video_exterior'/n) for n in scripts}
    receipt={'status':'verified additional camera diagnostic, model revision15 unchanged','owner':'soviet-housing-conversation-video-exterior','model_revision':15,'models_changed':False,'protected_models':current['protected_models'],'model_records':[{'variant':r['variant'],'model':r['model'],'sha256':r['model_sha256']} for r in current['records']],'source_hashes':sources,'frozen_input_count':len(frozen),'tests_passed':int(counts[0]),'test_log_sha256':sha(log),'new_render_count':len(manifest['records']),'board_count':len(boards['boards']),'pixel_review':reviewed,'camera_fit':{'path':str(OUT/'camera-fit16-constrained.json'),'sha256':sha(OUT/'camera-fit16-constrained.json'),'fit_rmse_pixels':fit['fit_rmse_pixels'],'withheld_rmse_pixels':fit['withheld_rmse_pixels'],'height_constraint_active':True,'original_camera_recovered':False,'limits':fit['limits']},'rejected_attempt':{'receipt':str(OUT/'camera-fit16.json'),'sha256':sha(OUT/'camera-fit16.json'),'source_archive':str(archive),'source_sha256':sha(archive),'reason':'Free solution below model ground; rejected as inspection camera.'},'render_manifest_sha256':sha(OUT/'final/manifest.json'),'boards_receipt_sha256':sha(OUT/'boards16.json'),'regression_admission_sha256':sha(OUT/'regression-admission16.json'),'regression_status':'blocked by central STOP; not launched','aesthetic_approval':False,'perfect_match':False,'pending':['entrance proportions, porch wear/roughness, canopy edge configuration','facade and joint regularity, glazing/reflections and remaining balconies','context/lighting and actual reference-camera uncertainty','Godot import/runtime, optimization, full collisions and gameplay integration'],'own_render_processes':own}
    target.write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('FINAL_VIEW16_OK models_unchanged2 protected14 frozen117 tests12 new_renders2 boards4 STOP_preserved no_owned_render_process')
if __name__=='__main__':main()
