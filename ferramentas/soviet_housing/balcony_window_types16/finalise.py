"""Seal16 accepted technical gates and source/preview/launcher identities."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_window_types16'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    assert not (UNIT/'delivery.json').exists()
    c=data(UNIT/'claim.json');assert c['owner']=='soviet-housing-conversation-video-exterior'
    launcher=ROOT/'Ver secao simetrica.vbs';protected=0
    for p,h in c['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p;protected+=1
    assert sha(UNIT/'launcher15.vbs')==c['protected'][str(launcher)]
    assert launcher.read_bytes().replace(b'balcony-window-types16',b'coherent-painted-wood15')==(UNIT/'launcher15.vbs').read_bytes()
    manifest=data(UNIT/'final/manifest.json');assert len(manifest['models'])==8
    for name,r in manifest['models'].items():
        assert sha(r['path'])==sha(UNIT/'inspecao'/(name+'.glb'))==r['sha256']
        if name in c['old_models']:assert r['sha256']==c['old_models'][name]['sha256']
        else:assert sha(UNIT/'corrected-a'/(name+'.glb'))==sha(UNIT/'corrected-b'/(name+'.glb'))==r['sha256']
    def resource(label):
        text=(UNIT/label).read_text();assert 'Traceback' not in text
        return json.loads(text.split('WINDOW16_RESOURCE_GREEN ',1)[1])
    resources=resource('corrected-resource-GREEN.log');assert resources==resource('corrected-repeat-GREEN.log')
    for name,r in resources['models'].items():assert manifest['models'][name]['sha256']==r['sha256']
    evidence={}
    for rel in ['native/native-windows.json','native-clips.json','doors/door-validation.json','launcher/acceptance.json']:
        r=data(UNIT/rel);assert r['passed'];evidence[rel]={'sha256':sha(UNIT/rel),'data':r}
    assert evidence['native/native-windows.json']['data']['seven_variants'] and evidence['native/native-windows.json']['data']['checks']==752
    assert evidence['launcher/acceptance.json']['data']['normal_close'] and not evidence['launcher/acceptance.json']['data']['owned_processes_remaining']
    source=Path(c['source_viewer'])
    for name in ['inspection_free.gd','access_doors.gd']:assert sha(UNIT/'inspecao'/name)==sha(source/name)
    for name in ['opening_windows.gd','native_windows.gd','native_clip.gd']:assert sha(UNIT/'inspecao'/name)==sha(TOOLS/name)
    for label,marker in [('native-windows.log','WINDOW16_NATIVE_GREEN'),('native-clips.log','WINDOW16_IMPORTED_CLIP_GREEN'),('native-doors.log','BALCONY_DOORS_NATIVE_RESULT'),('import.log','Godot Engine')]:
        text=(UNIT/label).read_text(encoding='utf-8',errors='replace');assert marker in text and all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error'])
    images={}
    for folder in ['native','presentation','doors','launcher']:
        for p in (UNIT/folder).glob('*.png'):
            with Image.open(p) as image:image.load();size=image.size
            images[str(p.relative_to(UNIT))]={'sha256':sha(p),'size':size}
    for p in UNIT.glob('*.png'):
        with Image.open(p) as image:image.load();size=image.size
        images[p.name]={'sha256':sha(p),'size':size}
    board=data(UNIT/'board.json');assert sha(board['board'])==board['sha256']
    for r in board['inputs']:assert sha(r['path'])==r['sha256']
    files={str(p):sha(p) for p in [*TOOLS.glob('*.py'),*TOOLS.glob('*.gd'),UNIT/'contract.json',UNIT/'claim.json',UNIT/'README.md',UNIT/'board.json',UNIT/'final/manifest.json',UNIT/'inspecao/inspection_free.gd',UNIT/'inspecao/balcony_generator.gd',UNIT/'inspecao/inspection.tscn',UNIT/'inspecao/project.godot',launcher,ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py',ROOT/'ferramentas/soviet_housing/balcony_access_doors10/test_clearance.py',ROOT/'ferramentas/soviet_housing/coherent_painted_wood15/exercise_ready.py',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py']}
    result={'unit':c['unit'],'owner':c['owner'],'status':'two_additional_types_technically_delivered_for_review','models':manifest['models'],'balcony_variant_count':7,'old_variant_count_preserved':5,'main_shell_unchanged':True,'source_variant':c['source_variant'],'source_sha256':c['source_sha256'],'resources':resources,'repeat_identical':True,'evidence':evidence,'images':images,'files':files,'entry':str(launcher),'viewer':str(UNIT/'inspecao'),'embedded_clip_seconds':1.0,'runtime_tween_seconds':.75,'window_key':'J','door_key':'P','raw_worker_outward_superseded_by_corrected_geometry':True,'failed_raw_stage_retained':True,'central_seam_artistic_metres':.004,'camera14_script_preserved':True,'protected_sources_verified':protected,'parent_inspected_board_and_ready_window':True,'human_appearance_approval':False,'campaign_integration':False,'main_catalog_modified':False,'general_regression_launched':False,'STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'free_bytes':shutil.disk_usage(ROOT).free,'limits':['Authored articulation, not mechanical simulation/certification.','Finite sweep checks only; no campaign collision/navigation validation.','Main shell GLB remains15; new enclosures are separately instanced libraries.','Inspector randomizes complete variants; existing finish alternatives remain historical, not another material lottery.']}
    with (UNIT/'delivery.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    pointer={'unit':c['unit'],'owner':c['owner'],'model':str(UNIT/'final/secao_simetrica.glb'),'sha256':manifest['models']['secao_simetrica']['sha256'],'new_models':{name:r for name,r in manifest['models'].items() if name.startswith(('glazed_slide','glazed_outward'))},'manifest':str(UNIT/'final/manifest.json'),'inspection':result['viewer'],'delivery':str(UNIT/'delivery.json'),'preview':str(UNIT/'novas-janelas-sacadas.png'),'appearance_approval':False,'campaign_integration':False,'prior_delivery':'docs/main/references/soviet-buildings/coherent-painted-wood15.json'}
    with (ROOT/'docs/main/references/soviet-buildings/balcony-window-types16.json').open('x',encoding='utf-8') as f:json.dump(pointer,f,indent=2,ensure_ascii=False)
    print('WINDOW16_DELIVERY_VERIFIED',json.dumps({'new_models':{n:r['sha256'] for n,r in pointer['new_models'].items()},'seven_types':True,'old_five_and_shell_exact':True,'decoded_images':len(images),'protected':protected,'native_checks':evidence['native/native-windows.json']['data']['checks'],'ready_launcher':True,'STOP':result['STOP_preserved']}))
if __name__=='__main__':main()
