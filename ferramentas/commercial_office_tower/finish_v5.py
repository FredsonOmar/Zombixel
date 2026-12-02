"""Deliver presentation-only shadow repair; retain rejected material studies."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-05'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    target=OUT/'Comparacao sombras dos frisos.png';receipt=OUT/'delivery-presentation.json'
    if target.exists() or receipt.exists():raise FileExistsError('Preserve existing delivery')
    pointer=json.loads((HERE/'current-v5.json').read_text(encoding='utf8'));model=ROOT/pointer['model']
    assert sha(model)==pointer['sha256']=='9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa'
    contract=json.loads((OUT/'contract.json').read_text(encoding='utf8'))
    preserved={p:sha(Path(p))==h for p,h in contract['snapshot'].items() if Path(p).name!='Abrir edificio comercial.vbs'};assert all(preserved.values())
    old_launcher=(OUT/'presentation-baseline/Abrir edificio comercial.vbs').read_text(encoding='utf8')
    actual=(ROOT/'Abrir edificio comercial.vbs').read_text(encoding='utf8')
    assert actual==old_launcher.replace('review_v4.py','review_v5.py').replace('revision-04/review-error.txt','revision-05/review-error.txt')
    qa=json.loads((OUT/'qa-canonical/report.json').read_text(encoding='utf8'));assert qa['sha256']==sha(model)
    assert len(qa['results'])==4 and all(x['listener_closed'] and x['launcher_exit']==0 for x in qa['results'][1:])
    views=['overview','entrance','corner','material','lobby','office','stairs','roof']
    matched={v:sha(OUT/'qa-canonical'/(v+'.png'))==sha(OUT/'qa-stage'/(v+'.png')) for v in views};assert all(matched.values())
    outside={v:sha(OUT/'qa-canonical'/(v+'.png'))==sha(ROOT/'output/commercial-office-tower/revision-04/qa-canonical'/(v+'.png')) for v in views if v!='material'};assert all(outside.values())
    # Recheck active GLB resources, not any rejected material candidate.
    names=['test_geometry_nodes_and_attributes_preserved','test_original_binary_only_declared_w_changed','test_unselected_materials_exact','test_material_map_slots_and_pixels','test_tangent_frame','test_repeatability','test_resources']
    with (OUT/'retained-model-tests.log').open('xb') as f:
        test=subprocess.run([sys.executable,str(HERE/'test_material_v4.py')]+['MaterialChecks.'+n for n in names],stdout=f,stderr=subprocess.STDOUT)
    assert test.returncode==0
    log=(OUT/'retained-model-tests.log').read_text(encoding='utf8');assert 'Ran 7 tests' in log and '\nOK' in log
    with (OUT/'retained-model-audit.log').open('xb') as f:
        audit=subprocess.run([sys.executable,str(ROOT/'ferramentas/fuel_station/validate.py'),'--report',str(OUT/'retained-model-resources.json'),str(model)],stdout=f,stderr=subprocess.STDOUT)
    assert audit.returncode==0
    before=OUT/'shadow-diagnostic/before.png';after=OUT/'qa-canonical/material.png'
    board=Image.new('RGB',(1800,940),'#edf1f3');draw=ImageDraw.Draw(board)
    title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',31);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
    draw.text((24,16),'Frisos — correção de sombras no visualizador',font=title,fill='#203944')
    draw.text((24,61),'Mesmo GLB04, câmera e luz. Sem alteração de textura, geometria, vidro ou interiores.',font=font,fill='#34505f')
    for x,image,label in [(24,before,'Antes — sombra serrilhada'),(910,after,'Depois — sombra mais precisa')]:
        draw.text((x,110),label,font=font,fill='#203944');im=Image.open(image).convert('RGB').crop((0,300,1440,880));im.thumbnail((864,700));board.paste(im,(x,157))
    draw.text((24,555),'Correção localizada no botão Acabamento; demais vistas preservadas pixel a pixel.',font=font,fill='#34505f')
    draw.text((24,600),'Os estudos de sujeira extra não foram adotados. A aparência realista completa continua pendente.',font=font,fill='#34505f')
    board.save(target);Image.open(target).load()
    sources=OUT/'source-final';sources.mkdir(exist_ok=False)
    source_names=['viewer_v5.js','viewer_v5.html','review_v5.py','verify_browser_v5.cjs','inspect_contacts_v5.cjs','inspect_shadow_v5.cjs','build_v5.py','build_v5_ref.py','test_contacts_v5.py','finish_v5.py']
    for n in source_names:shutil.copy2(HERE/n,sources/n)
    report={'model_revision':'04','presentation_revision':'05','model':str(model),'sha256':sha(model),'canonical_model_changed':False,'materials_changed_in_delivery':False,'geometry_changed':False,'change':'Higher-resolution tight-frustum shadow map with bounded bias only for facade-trim close; old shadow settings restored outside close. Camera-only trim framing added.','material_trials':{'candidate-b':'not adopted: visual gain insufficient','candidate-c':'not adopted: gain uncertain at delivery scale','candidate-guide':'not adopted: visible but flattened/blotchy scalar-photo marks; no promotion'},'material_tests':{'active_model_tests':7,'passed':True,'log':'retained-model-tests.log','gameplay_tests':False},'canonical_browser_qa':'qa-canonical/report.json','canonical_captures_match_inspected_stage':matched,'other_views_byte_identical_to04':outside,'comparison':{'path':str(target),'sha256':sha(target),'before':str(before),'before_sha256':sha(before),'after':str(after),'after_sha256':sha(after),'equal_camera_and_light':True,'unmodified_model04_both_sides':True},'sources':{str(HERE/n):sha(HERE/n) for n in source_names},'source_snapshot_unchanged_except_declared_launcher':preserved,'human_appearance_approved':False,'full_photorealism_achieved':False,'gameplay_integrated':False,'regression_general_run':False,'launcher':str(ROOT/'Abrir edificio comercial.vbs'),'viewer_bytes':{'html':(OUT/'review.html').stat().st_size,'runtime':(OUT/'review-runtime.js').stat().st_size,'reused_vendor':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'reused_model':model.stat().st_size}}
    receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
