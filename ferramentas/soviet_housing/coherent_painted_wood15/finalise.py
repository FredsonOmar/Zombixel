"""Seal delivered15 model/variants, inspected previews and actual ready launcher."""
from pathlib import Path
import json,hashlib,shutil
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
TOOLS=ROOT/'ferramentas/soviet_housing/coherent_painted_wood15'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def main():
    assert not (UNIT/'delivery.json').exists()
    c=data(UNIT/'claim.json');assert c['owner']=='soviet-housing-conversation-video-exterior'
    launcher=ROOT/'Ver secao simetrica.vbs'
    protected=0
    for path,h in c['protected'].items():
        if Path(path)==launcher:continue
        assert sha(path)==h,path;protected+=1
    assert sha(UNIT/'launcher14.vbs')==c['protected'][str(launcher)]
    assert launcher.read_bytes().replace(b'coherent-painted-wood15',b'balcony-threshold-shadow14')==(UNIT/'launcher14.vbs').read_bytes()
    technical=data(UNIT/'technical.json');manifest=data(UNIT/'final/manifest.json')
    for name,h in technical['models'].items():
        assert all(sha(UNIT/folder/(name+'.glb'))==h for folder in ['candidate','repeat','final','inspecao'])
        assert manifest['models'][name]['sha256']==h
    source_viewer=Path(c['source_viewer'])
    for name in ['inspection_free.gd','access_doors.gd','balcony_generator.gd','inspection.tscn']:
        assert sha(UNIT/'inspecao'/name)==sha(source_viewer/name),name
    p1=(UNIT/'inspecao/project.godot').read_bytes();p0=(source_viewer/'project.godot').read_bytes()
    assert p1.replace(b'hermes_coherent_painted_wood15_inspection',b'hermes_balcony_threshold14_inspection')==p0
    evidence={}
    for rel in ['doors/door-validation.json','generation/generation-validation.json','animation.json','ui.json','shadow-camera/native.json','launcher-ready/acceptance.json']:
        record=data(UNIT/rel);assert record['passed'];evidence[rel]={'sha256':sha(UNIT/rel),'data':record}
    assert evidence['launcher-ready/acceptance.json']['data']['normal_close'] and not evidence['launcher-ready/acceptance.json']['data']['owned_processes_remaining']
    assert not data(UNIT/'launcher/pixel-review.json')['qualifying']
    assert sha(UNIT/'launcher-ready/executed-helper.py')=='49a65f453d049a1c3b6b16a136c17119c771d0751c616c3e8d9cc72061cd33e4'
    for name,marker in [('GREEN.log','COHERENT15_RESOURCE_GREEN'),('repeat.log','COHERENT15_BUILT'),('doors.log','BALCONY_DOORS_NATIVE_RESULT'),('generation.log','BALCONY_GENERATION_RESULT'),('animation.log','DOOR_IMPORTED_ANIMATION_GREEN'),('ui.log','VARIANTS_UI_RESULT'),('shadow-camera.log','SHADOW14_NATIVE_GREEN')]:
        text=(UNIT/name).read_text(encoding='utf-8',errors='replace');assert marker in text and all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error']),name
    images={}
    for folder in ['baseline14','candidate15','generation','doors','shadow-camera','launcher','launcher-ready']:
        for path in (UNIT/folder).glob('*.png'):
            with Image.open(path) as im:im.load();size=im.size
            images[str(path.relative_to(UNIT))]={'sha256':sha(path),'size':size}
    for path in UNIT.glob('*.png'):
        with Image.open(path) as im:im.load();size=im.size
        images[path.name]={'sha256':sha(path),'size':size}
    board=data(UNIT/'boards.json')
    assert sha(board['comparison']['image'])==board['comparison']['sha256']
    for pair in board['comparison']['inputs']:assert sha(pair['path'])==pair['sha256']
    for sheet in board['sheets'].values():
        assert sha(sheet['image'])==sheet['sha256']
        for path,h in sheet['sources'].items():assert sha(path)==h
    with Image.open(UNIT/'baseline14/porta-preservada.png') as im:before=np.array(im.convert('RGB'),dtype=float)
    with Image.open(UNIT/'candidate15/porta-preservada.png') as im:after=np.array(im.convert('RGB'),dtype=float)
    controls={'door_full_capture_mae_rgb8':float(np.abs(before-after).mean()),'door_capture_byte_identical':sha(UNIT/'baseline14/porta-preservada.png')==sha(UNIT/'candidate15/porta-preservada.png')}
    files={str(p):sha(p) for p in [*TOOLS.glob('*.py'),*TOOLS.glob('*.gd'),UNIT/'README.md',UNIT/'claim.json',UNIT/'boards.json',UNIT/'technical.json',UNIT/'final/manifest.json',UNIT/'inspecao/inspection_free.gd',UNIT/'inspecao/inspection.tscn',UNIT/'inspecao/project.godot',launcher]}
    result={'unit':c['unit'],'owner':c['owner'],'status':'technically_delivered_for_visual_review','model':str(UNIT/'final/secao_simetrica.glb'),'sha256':technical['models']['secao_simetrica'],'model_files':manifest['models'],'selected_scope':'Window and glazed-balcony frames, as explicitly confirmed by user','selected_source_parts':{'shell':348,'glazed_libraries':44,'total':392},'count_unit':'authored source parts, not instantiated count or unique models','preserved_sills':26,'geometry_normals_and_unrelated_corner_attributes_exact':True,'source_definitions_and_binary_prefix_exact':True,'style13_images_and_factors_exact':True,'source_provenance':str(Path(c['style_root'])/'textures/provenance.json'),'repeat_identical':True,'camera14_script_exact':True,'entry':str(launcher),'viewer':str(UNIT/'inspecao'),'evidence':evidence,'images':images,'source_and_helpers':files,'pixel_controls':controls,'ready_launcher_parent_pixels_inspected':True,'rejected_launcher_attempt':'launcher/launcher-window.png is splash; not qualifying evidence','executed_launcher_helper':str(UNIT/'launcher-ready/executed-helper.py'),'current_helper_only_adds_default_spread_initialization':True,'early_conjunto_is_partial_crop':True,'qualified_full_overviews':['generation/mistura-semente-4242.png','shadow-camera/conjunto.png','launcher-ready/ready-window.png'],'protected_sources_verified':protected,'STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'central_regression_launched':False,'campaign_integration':False,'main_catalog_modified':False,'human_appearance_approval':False,'free_bytes':shutil.disk_usage(ROOT).free}
    with (UNIT/'delivery.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
    pointer={'unit':c['unit'],'owner':c['owner'],'model':result['model'],'sha256':result['sha256'],'manifest':str(UNIT/'final/manifest.json'),'inspection':result['viewer'],'delivery':str(UNIT/'delivery.json'),'preview':str(UNIT/'caixilhos-antes-depois.png'),'appearance_approval':False,'campaign_integration':False,'prior_delivery':'docs/main/references/soviet-buildings/balcony-threshold-shadow14.json'}
    with (ROOT/'docs/main/references/soviet-buildings/coherent-painted-wood15.json').open('x',encoding='utf-8') as f:json.dump(pointer,f,indent=2,ensure_ascii=False)
    print('COHERENT15_DELIVERY_VERIFIED',json.dumps({'sha256':result['sha256'],'selected_parts':392,'repeated_files':len(technical['models']),'decoded_images':len(images),'protected':protected,'controls':controls,'ready_launcher_verified':True,'STOP':result['STOP_preserved']}))
if __name__=='__main__':main()
