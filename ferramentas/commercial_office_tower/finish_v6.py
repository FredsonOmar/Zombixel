"""Freeze the inspected runtime-glass increment; no GLB publication implied."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-06'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    board_path=OUT/'Comparacao vidro da fachada.png';receipt=OUT/'delivery-runtime-glass.json'
    if board_path.exists() or receipt.exists():raise FileExistsError('Existing evidence preserved')
    pointer=json.loads((HERE/'current-v6.json').read_text(encoding='utf8'));model=ROOT/pointer['model'];digest=sha(model)
    assert digest==pointer['sha256']=='9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa'
    contract=json.loads((OUT/'contract.json').read_text(encoding='utf8'))
    preserved={p:sha(Path(p))==v for p,v in contract['snapshot'].items() if Path(p).name!='Abrir edificio comercial.vbs'};assert all(preserved.values())
    old=(OUT/'canonical-baseline/Abrir edificio comercial.vbs').read_text(encoding='utf8');live=(ROOT/'Abrir edificio comercial.vbs').read_text(encoding='utf8')
    assert live==old.replace('review_v5.py','review_v6.py').replace('revision-05/review-error.txt','revision-06/review-error.txt')
    qa=json.loads((OUT/'qa-canonical/report.json').read_text(encoding='utf8'));assert qa['sha256']==digest and len(qa['results'])==4
    assert qa['results'][0]['views']==9 and all(x['listener_closed'] and x['launcher_exit']==0 for x in qa['results'][1:])
    optdir=OUT/'optical-final-resize-02';opt=json.loads((optdir/'report.json').read_text(encoding='utf8'))
    assert opt['model_sha256']==digest and opt['shader_sha256']==sha(HERE/'facade_glass_v6.js') and opt['runtime_sha256']==sha(HERE/'viewer_v6.js')
    assert len(opt['selection']['glass'])==20 and opt['geometry_identity_preserved'] and opt['other_material_identity_preserved'] and opt['errors']==[]
    unit=json.loads((OUT/'shader-test-results.json').read_text());assert unit['tests']==[{'case':'shader-red','exit':1},{'case':'shader-green','exit':0}] and all(unit['canonical_stage_capture_matches'].values())
    green=(OUT/'shader-green.log').read_text(encoding='utf8');assert 'tests 3' in green and 'pass 3' in green and 'fail 0' in green
    controls={}
    for view in ['glass','corner']:
        a=np.array(Image.open(optdir/(view+'-sheet.png')).convert('RGB'),dtype=int)[150:900]
        row={}
        for mode in ['zero','hidden','baseline']:
            b=np.array(Image.open(optdir/(view+'-'+mode+'.png')).convert('RGB'),dtype=int)[150:900]
            delta=np.max(np.abs(a-b),axis=2);count=int(np.count_nonzero(delta));assert count>0
            row[mode]={'different_body_pixels':count,'maximum_code_delta':int(delta.max())}
        assert sha(optdir/(view+'-sheet.png'))==sha(optdir/(view+'-restored.png'));controls[view]=row
    before=OUT/'qa-canonical/glass-before-button.png';after=OUT/'qa-canonical/glass.png'
    board=Image.new('RGB',(1900,920),'#edf1f3');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21);title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',31)
    draw.text((22,14),'Vidro da fachada — material de inspeção, ganho localizado',font=title,fill='#203944')
    draw.text((22,60),'Mesma câmera, luz e entorno no A/B. Arquitetura, interiores e bytes do GLB04 preservados.',font=font,fill='#34505f')
    ref=Image.open(ROOT/'references/commercial_office_tower/finish-detail/193673a5_image.png').convert('RGB');ref.thumbnail((410,710));board.paste(ref,(22,157));draw.text((22,115),'Referência de estilo',font=font,fill='#203944')
    for x,source,label in [(470,before,'Antes — vidro do GLB04'),(1180,after,'Depois — material do visualizador')]:
        im=Image.open(source).convert('RGB').crop((350,160,1410,890));im.thumbnail((690,540));board.paste(im,(x,157));draw.text((x,115),label,font=font,fill='#203944')
    notes=['Menos película verde uniforme e mais contraste de profundidade.', 'Reflexos do entorno simplificado ainda fracos; interiores continuam bastante expostos.', 'Aplicado a dois materiais / vinte grupos de malha da fachada, não às portas da entrada.', 'Não gravado no GLB. Sem refração traçada, calibração física ou integração Godot.', 'Aprovação humana e realismo completo continuam pendentes.']
    y=685
    for line in notes:draw.text((470,y),line,font=small,fill='#34505f');y+=37
    board.save(board_path);Image.open(board_path).load()
    own_sources=['facade_glass_v6.js','viewer_v6.js','viewer_v6.html','review_v6.py','verify_browser_v6.cjs','inspect_glass_v6.cjs','test_glass_v6.cjs','glass_sheet_v6.py','finish_v6.py']
    sources=OUT/'source-final';sources.mkdir(exist_ok=False)
    for n in own_sources:shutil.copy2(HERE/n,sources/n)
    shared=['review_glock19.py','light_asset_catalog.py','open_asset_catalog.py','asset_preview_server.py','fuel_station/validate.py','catalog_ui/vendor.js']
    deps={str(HERE/n):sha(HERE/n) for n in own_sources};deps.update({str(ROOT/'ferramentas'/n):sha(ROOT/'ferramentas'/n) for n in shared})
    report={'model_revision':'04','presentation_revision':'06','model':str(model),'sha256':digest,'GLB_changed':False,'geometry_changed':False,'other_materials_changed':False,'delivery_scope':'Runtime optical material on FacadeGlass/CornerGlass; no GLB-exported shader, native Godot consumer or gameplay integration','selected_mesh_batches':20,'selected_materials':['FacadeGlass','CornerGlass'],'entrance_glass_changed':False,'method':'Neutral absorbing alpha-sheet, two-interface Fresnel weighting, existing environment/specular lobe used as internal mirror carrier; no diffuse overlay. Artistic IOR1.5, reflection gain1.5, neutral transmission0.45, roughness0.035. Not calibrated and not traced refraction.','visual_gain':'Less uniform green veil, clearer depth contrast; reflection remains limited and interiors still exposed. Increment retained only for review.','clear_first_trial':'first-glass, not adopted: excessive X-ray exposure','optical_controls':{'report':'optical-final-resize-02/report.json','pixel_differences':controls,'restored_sheet_byte_identical':True,'geometry_identity_preserved':True,'other_material_identity_preserved':True},'shader_unit_tests':{'passed':3,'baseline_RED_exit':1,'candidate_GREEN_exit':0,'gameplay_tests':False},'browser_qa':'qa-canonical/report.json','views':9,'canonical_matches_parent_inspected_stage':unit['canonical_stage_capture_matches'],'shader_compare_button_tested':True,'interior_visibility_preserved_during_compare':True,'startup_resize':'Fixed a resize arriving during async GLB load; failed partial-canvas optical-final captures retained. CSS float height drift in optical-final-resize retained, observer now rounds CSS bounds to display pixels.','dependencies':deps,'preserved_snapshot_except_declared_launcher':preserved,'comparison':{'path':str(board_path),'sha256':sha(board_path),'before':str(before),'before_sha256':sha(before),'after':str(after),'after_sha256':sha(after)},'human_appearance_approved':False,'full_photorealism_achieved':False,'native_Godot_material_implemented':False,'gameplay_integrated':False,'main_catalog_republished':False,'viewer_sizes_bytes':{'html':(OUT/'review.html').stat().st_size,'runtime_including_shader':(OUT/'review-runtime.js').stat().st_size,'reused_vendor':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'reused_model':model.stat().st_size}}
    receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
