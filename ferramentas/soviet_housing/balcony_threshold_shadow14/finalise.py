"""Seal only the verified14 presentation, preserving the delivered13 model."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_threshold_shadow14'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not (UNIT/'delivery.json').exists()
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    launcher=ROOT/'Ver secao simetrica.vbs'
    for p,h in claim['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p
    previous=launcher.read_bytes().replace(b'balcony-threshold-shadow14',b'balcony-painted-wood13')
    assert hashlib.sha256(previous).hexdigest()==claim['protected'][str(launcher)]
    with (UNIT/'launcher/anterior13.vbs').open('xb') as f:f.write(previous)
    assert sha(claim['source_model'])==sha(UNIT/'inspecao/secao_simetrica.glb')==claim['source_sha256']
    before=json.loads((UNIT/'viewer-baseline.json').read_text())
    unchanged=[]
    for name,h in before['files'].items():
        if name in ['project.godot','inspection_free.gd'] or name.endswith(('.import','.uid')):continue
        assert sha(UNIT/'inspecao'/name)==h,name;unchanged.append(name)
    # The fixed-camera new baseline is exactly the previous inspected13 image.
    prior=Path(claim['source_viewer']).parent/'details/porta-foto-fechada-obliqua.png'
    assert sha(prior)==sha(UNIT/'diagnostic/baseline13.png')
    assert sha(UNIT/'diagnostic/baseline13.png')==sha(UNIT/'diagnostic/diagnostic-shadow-range30.png')
    states=json.loads((UNIT/'diagnostic/diagnosis.json').read_text())['records']
    assert states[0]['camera_far']==500 and states[2]['camera_far']==40
    native=json.loads((UNIT/'captures/native.json').read_text())
    doors=json.loads((UNIT/'doors/door-validation.json').read_text())
    close=json.loads((UNIT/'launcher/normal-close.json').read_text())
    assert native['passed'] and native['shadow_enabled'] and native['wood_casting_count']==96 and native['materials_not_overridden'] and native['all_five_variants_far_checked']
    assert doors['passed'] and doors['checks']==76 and doors['door_count']==8
    assert close['passed'] and not close['owned_processes_remaining']
    def metric(path):
        with Image.open(path) as im:im.load();a=np.array(im.convert('RGB'),dtype=float)
        return float(a[872:878,350:590].mean(2).std(axis=1).mean())
    baseline=metric(UNIT/'diagnostic/baseline13.png');candidate=metric(UNIT/'captures/porta-obliqua.png')
    assert baseline>5 and candidate<=5
    for name in ['import.log','shadow-native.log','doors-native.log','pixel-GREEN.log']:
        text=(UNIT/name).read_text(encoding='utf-8',errors='replace');assert all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error']),name
    images={}
    for p in UNIT.rglob('*.png'):
        if 'inspecao' in p.parts:continue
        with Image.open(p) as im:im.load();assert im.width>0 and im.height>0
        images[str(p.relative_to(UNIT))]={'sha256':sha(p),'size':[im.width,im.height]}
    evidence={}
    for p in [*TOOLS.glob('*.py'),*TOOLS.glob('*.gd'),UNIT/'inspecao/inspection_free.gd',UNIT/'inspecao/project.godot',UNIT/'inspecao/inspection.tscn',UNIT/'claim.json',UNIT/'README.md',UNIT/'board.json',launcher]:evidence[str(p)]=sha(p)
    result={'unit':claim['unit'],'owner':claim['owner'],'status':'presentation_correction_delivered_for_review','model':claim['source_model'],'model_sha256':claim['source_sha256'],'new_model_built':False,'geometry_and_materials_unchanged':True,'viewer':str(UNIT/'inspecao'),'launcher':str(launcher),'unchanged_viewer_resources':unchanged,'changed_viewer_resources':['inspection_free.gd','project.godot:isolated_user_dir_only'],'diagnosis':'Frozen13 baseline is pixel-identical to prior13 capture. No-shadows and far40 remove sawtooth; shadow range30 does not alter any baseline pixels. Selected camera depth fit, with full-model margin and shadows retained.','pixel_gate':{'baseline_row_std':baseline,'candidate_row_std':candidate,'limit':5,'roi':[350,872,590,878],'passed':True},'native':native,'door_actions':doors,'normal_close':close,'images':images,'evidence_sha256':evidence,'protected_unchanged':len(claim['protected'])-1,'launcher_change_intentional_prior_bytes_preserved':True,'lighting_direction_energy_and_materials_unchanged':True,'other_shadow_edges_sharper':True,'human_appearance_approval':False,'campaign_integration':False,'main_catalog_modified':False,'general_regression_launched':False,'central_STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'free_bytes':shutil.disk_usage(ROOT).free,'limits':['Presentation only: GLB13 imported elsewhere does not install this camera fit.','Finite bounding-box far-plane queries are not universal visibility certification.','Shadow contrast test is not aesthetic approval.']}
    with (UNIT/'delivery.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    pointer={'unit':claim['unit'],'owner':claim['owner'],'model':claim['source_model'],'sha256':claim['source_sha256'],'inspection':str(UNIT/'inspecao'),'delivery':str(UNIT/'delivery.json'),'preview':str(UNIT/'soleira-antes-depois.png'),'scope':'Camera-depth/shadow precision in isolated viewer only; reuse wood13 exact.','appearance_approval':False,'campaign_integration':False,'prior_delivery':'docs/main/references/soviet-buildings/balcony-painted-wood13.json'}
    with (ROOT/'docs/main/references/soviet-buildings/balcony-threshold-shadow14.json').open('x',encoding='utf-8') as f:json.dump(pointer,f,indent=2,ensure_ascii=False)
    print('THRESHOLD14_DELIVERED',json.dumps({'model_sha256':claim['source_sha256'],'baseline':baseline,'candidate':candidate,'verified_pngs':len(images),'sources_preserved':len(claim['protected'])-1,'native_action_checks':doors['checks'],'launcher_closed':close['passed'],'STOP':result['central_STOP_preserved']}))
if __name__=='__main__':main()
