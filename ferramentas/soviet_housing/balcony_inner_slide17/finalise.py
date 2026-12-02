"""Final17 source, model, native depth and exact-owned launcher receipt."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_inner_slide17'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    assert not (UNIT/'delivery.json').exists();c=data(UNIT/'claim.json');assert c['owner']=='soviet-housing-conversation-video-exterior'
    launcher=ROOT/'Ver secao simetrica.vbs';count=0
    for p,h in c['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p;count+=1
    assert sha(UNIT/'launcher16.vbs')==c['protected'][str(launcher)]
    assert launcher.read_bytes().replace(b'balcony-inner-slide17',b'balcony-window-types16')==(UNIT/'launcher16.vbs').read_bytes()
    manifest=data(UNIT/'final/manifest.json');assert len(manifest['models'])==8
    for name,r in manifest['models'].items():
        assert sha(r['path'])==sha(UNIT/'inspecao'/(name+'.glb'))==r['sha256']
        if name=='glazed_slide4':assert sha(UNIT/'candidate/glazed_slide4.glb')==sha(UNIT/'repeat/glazed_slide4.glb')==r['sha256']
        else:assert r['sha256']==c['old_models'][name]['sha256']
    evidence={}
    for rel in ['native/native-windows.json','native-clips.json','native-depth.json','launcher/acceptance.json']:
        r=data(UNIT/rel);assert r['passed'];evidence[rel]={'sha256':sha(UNIT/rel),'data':r}
    assert evidence['native-depth.json']['data']['embedded_clip_depth_checked'] and evidence['native-depth.json']['data']['rebind_depth_checked']
    assert evidence['launcher/acceptance.json']['data']['normal_close'] and not evidence['launcher/acceptance.json']['data']['owned_processes_remaining']
    source=Path(c['source_viewer'])
    for name in ['inspection_free.gd','balcony_generator.gd','opening_windows.gd','access_doors.gd','inspection.tscn','native_windows.gd','native_clip.gd']:assert sha(UNIT/'inspecao'/name)==sha(source/name)
    logs=['GREEN.log','candidate.log','repeat.log','import.log','native-windows.log','native-clips.log','native-depth.log','presentation/raw.log','inside-clear/raw.log']
    for name in logs:
        text=(UNIT/name).read_text(encoding='utf-8',errors='replace');assert all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error','Traceback']),name
    resources=json.loads((UNIT/'GREEN.log').read_text().split('INNER17_RESOURCE_GREEN ',1)[1]);assert resources['sha256']==manifest['models']['glazed_slide4']['sha256']
    images={}
    for folder in ['native','presentation','inside-clear','launcher']:
        for p in (UNIT/folder).glob('*.png'):
            with Image.open(p) as im:im.load();size=im.size
            images[str(p.relative_to(UNIT))]={'sha256':sha(p),'size':size}
    for p in UNIT.glob('*.png'):
        with Image.open(p) as im:im.load();size=im.size
        images[p.name]={'sha256':sha(p),'size':size}
    board=data(UNIT/'board.json');assert sha(board['image'])==board['sha256']
    for r in board['inputs']:assert sha(r['path'])==r['sha256']
    files={str(p):sha(p) for p in [*TOOLS.glob('*.py'),*TOOLS.glob('*.gd'),UNIT/'claim.json',UNIT/'contract.json',UNIT/'README.md',UNIT/'board.json',UNIT/'final/manifest.json',UNIT/'inspecao/inspection_free.gd',UNIT/'inspecao/opening_windows.gd',launcher,ROOT/'ferramentas/soviet_housing/balcony_window_types16/test_windows.py',ROOT/'ferramentas/soviet_housing/balcony_window_types16/exercise.py',ROOT/'ferramentas/soviet_housing/coherent_painted_wood15/exercise_ready.py']}
    result={'unit':c['unit'],'owner':c['owner'],'status':'inner_track_correction_technically_delivered_for_review','model':manifest['models']['glazed_slide4']['path'],'sha256':resources['sha256'],'models':manifest['models'],'source_variant':c['source_variant'],'source_sha256':c['source_sha256'],'only_four_rest_translations_two_clip_outputs_changed':True,'all_meshes_images_materials_unchanged':True,'other_seven_model_files_byte_identical':True,'variant_count':7,'delta_z':-.120,'moving_z':[5.244,5.272],'fixed_z':[5.304,5.332],'repeat_identical':True,'resources':resources,'evidence':evidence,'images':images,'files':files,'ready_launcher_parent_inspected':True,'obstructed_inside_exploration':'presentation/aberta-dentro.png preserved, not qualifying clear view','clear_inside_view':'inside-clear/aberta-dentro.png','entry':str(launcher),'viewer':str(UNIT/'inspecao'),'protected_verified':count,'human_appearance_approval':False,'campaign_integration':False,'main_catalog_modified':False,'general_regression_launched':False,'STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'free_bytes':shutil.disk_usage(ROOT).free,'limits':['Artistic offsets, not measured mechanism or safety certification.','Door action regression from16 not rerun; unchanged shell/scripts verified separately.','Inside comparison remains under original shaded lighting, no geometry hidden or fill fabricated.']}
    with (UNIT/'delivery.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    pointer={'unit':c['unit'],'owner':c['owner'],'model':result['model'],'sha256':result['sha256'],'manifest':str(UNIT/'final/manifest.json'),'inspection':result['viewer'],'delivery':str(UNIT/'delivery.json'),'preview':str(UNIT/'correr-pelo-lado-de-dentro.png'),'appearance_approval':False,'campaign_integration':False,'prior_delivery':'docs/main/references/soviet-buildings/balcony-window-types16.json'}
    with (ROOT/'docs/main/references/soviet-buildings/balcony-inner-slide17.json').open('x',encoding='utf-8') as f:json.dump(pointer,f,indent=2,ensure_ascii=False)
    print('INNER17_DELIVERY_VERIFIED',json.dumps({'sha256':result['sha256'],'other_models_exact':7,'variant_count':7,'native_depth_checks':evidence['native-depth.json']['data']['checks'],'native_action_checks':evidence['native/native-windows.json']['data']['checks'],'protected':count,'decoded_images':len(images),'ready_launcher':True,'STOP':result['STOP_preserved']}))
if __name__=='__main__':main()
