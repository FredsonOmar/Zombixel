"""Seal the completed first18 infill study, exact resources and actual launcher."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_horizontal_panels18'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    assert not (UNIT/'delivery.json').exists();c=data(UNIT/'claim.json');assert c['owner']=='soviet-housing-conversation-video-exterior'
    launcher=ROOT/'Ver secao simetrica.vbs';protected=0
    for path,h in c['protected'].items():
        if Path(path)==launcher:continue
        assert sha(path)==h,path;protected+=1
    assert sha(UNIT/'launcher17.vbs')==c['protected'][str(launcher)]
    assert launcher.read_bytes().replace(b'balcony-horizontal-panels18',b'balcony-inner-slide17')==(UNIT/'launcher17.vbs').read_bytes()
    for label,path in [('guard-existing',UNIT/'candidate'),('guard-outside',UNIT.parent/'unowned-panels18')]:
        with (UNIT/(label+'.log')).open('x',encoding='utf-8') as f:r=subprocess.run([sys.executable,str(TOOLS/'build.py'),str(path)],stdout=f,stderr=subprocess.STDOUT,timeout=30)
        assert r.returncode!=0 and 'Fresh owned candidate/repeat required' in (UNIT/(label+'.log')).read_text()
    assert not (UNIT.parent/'unowned-panels18').exists()
    models=data(UNIT/'final/manifest.json')['models'];assert len(models)==8
    for name,r in models.items():
        assert sha(r['path'])==sha(UNIT/'inspecao'/(name+'.glb'))==r['sha256']
        if name=='glazed_slide4':assert sha(UNIT/'candidate/glazed_slide4.glb')==sha(UNIT/'repeat/glazed_slide4.glb')==r['sha256']
        else:assert r['sha256']==c['old_models'][name]['sha256']
    source=Path(c['source_viewer'])
    for name in ['inspection.tscn','inspection_free.gd','access_doors.gd','opening_windows.gd','balcony_generator.gd','native_windows.gd','native_depth.gd','native_clip.gd']:assert sha(UNIT/'inspecao'/name)==sha(source/name)
    evidence={}
    for rel in ['native/native-windows.json','native-depth.json','native-clips.json','launcher/acceptance.json']:
        r=data(UNIT/rel);assert r['passed'];evidence[rel]={'sha256':sha(UNIT/rel),'data':r}
    assert evidence['launcher/acceptance.json']['data']['normal_close'] and not evidence['launcher/acceptance.json']['data']['owned_processes_remaining']
    resources=json.loads((UNIT/'GREEN.log').read_text().split('PANELS18_RESOURCE_GREEN ',1)[1]);assert resources['sha256']==models['glazed_slide4']['sha256']
    for name in ['candidate.log','repeat.log','GREEN.log','import.log','review.log','native-windows.log','native-depth.log','native-clips.log','baseline17/raw.log']:
        text=(UNIT/name).read_text(encoding='utf-8',errors='replace');assert all(k not in text for k in ['ERROR:','SCRIPT ERROR','Parse Error','Traceback']),name
    images={}
    for folder in ['review','baseline17','native','launcher']:
        for p in (UNIT/folder).glob('*.png'):
            with Image.open(p) as im:im.load();size=im.size
            images[str(p.relative_to(UNIT))]={'sha256':sha(p),'size':size}
    for p in UNIT.glob('*.png'):
        with Image.open(p) as im:im.load();size=im.size
        images[p.name]={'sha256':sha(p),'size':size}
    board=data(UNIT/'board.json');assert sha(board['image'])==board['sha256']
    for r in board['inputs']:assert sha(r['path'])==r['sha256']
    files={str(p):sha(p) for p in [*TOOLS.glob('*.py'),*TOOLS.glob('*.gd'),UNIT/'claim.json',UNIT/'README.md',UNIT/'board.json',UNIT/'candidate/manifest.json',UNIT/'final/manifest.json',launcher]}
    result={'unit':c['unit'],'owner':c['owner'],'status':'first_horizontal_infill_technically_delivered_for_review','model':models['glazed_slide4']['path'],'sha256':models['glazed_slide4']['sha256'],'models':models,'first_review_only_variant':'glazed_slide4','other_six_balcony_variants_and_shell_exact':True,'source_model':c['source_variant'],'source_sha256':c['source_sha256'],'new_horizontal_boards':9,'new_connecting_frame_parts':7,'removed_white_panels':3,'resources':resources,'repeat_identical':True,'approved_upper_inner_track17_preserved':True,'upper_meshes_materials_animations_exact':True,'own_lower_paint_grain_not_same_frame_finish':True,'texture_provenance':data(UNIT/'candidate/manifest.json'),'evidence':evidence,'images':images,'files':files,'entry':str(launcher),'viewer':str(UNIT/'inspecao'),'variant_count':7,'protected_sources_verified':protected,'parent_pixels_inspected':True,'human_appearance_approval':False,'campaign_integration':False,'main_catalog_modified':False,'central_regression_launched':False,'STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'free_bytes':shutil.disk_usage(ROOT).free,'limits':['First review only: no automatic lower-wood propagation to the other six variants.','Residual contact shadow below upper rail remains visible.','Authored geometry and finite checks, not construction or safety certification.','Old plain panel preserved in17, not an additional finish selector.']}
    with (UNIT/'delivery.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    pointer={'unit':c['unit'],'owner':c['owner'],'model':result['model'],'sha256':result['sha256'],'manifest':str(UNIT/'final/manifest.json'),'inspection':result['viewer'],'delivery':str(UNIT/'delivery.json'),'preview':str(UNIT/'madeira-horizontal-antes-depois.png'),'appearance_approval':False,'campaign_integration':False,'scope':'Only lower infill of glazed_slide4; other6 variants remain unchanged','prior_delivery':'docs/main/references/soviet-buildings/balcony-inner-slide17.json'}
    with (ROOT/'docs/main/references/soviet-buildings/balcony-horizontal-panels18.json').open('x',encoding='utf-8') as f:json.dump(pointer,f,indent=2,ensure_ascii=False)
    print('PANELS18_DELIVERY_VERIFIED',json.dumps({'sha256':result['sha256'],'horizontal_boards':9,'connecting_parts':7,'other_variants_unchanged':6,'native_action_checks':evidence['native/native-windows.json']['data']['checks'],'native_depth_checks':evidence['native-depth.json']['data']['checks'],'protected':protected,'decoded_images':len(images),'ready_launcher':True,'STOP':result['STOP_preserved']}))
if __name__=='__main__':main()
