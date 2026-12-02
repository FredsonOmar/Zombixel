"""Finalize exact native evidence without overwriting earlier blocked attempts."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/commercial-office-tower/revision-07';PROJECT=OUT/'godot-inspection';RUN=OUT/'attempt-04'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    board_path=OUT/'Comparacao vidro no Godot.png';report_path=OUT/'delivery-native.json'
    if board_path.exists() or report_path.exists():raise FileExistsError('Final evidence exists')
    contract=json.loads((OUT/'contract.json').read_text(encoding='utf8'));preserved={p:sha(Path(p))==v for p,v in contract['protected'].items()};assert all(preserved.values())
    pin=json.loads((OUT/'viewer-pin.json').read_text(encoding='utf8'));assert all(sha(PROJECT/p)==v for p,v in pin['source_files'].items())
    state=json.loads((RUN/'state.json').read_text(encoding='utf8'));qa=json.loads((RUN/'native-report.json').read_text(encoding='utf8'))
    assert state['phase']=='passed' and all(x['exit']==0 for x in state['engine_launches'])
    assert qa['count']==len(qa['checks'])==555 and qa['failures']==0 and all(x['passed'] for x in qa['checks'])
    assert qa['renderer']=='forward_plus' and qa['selected_batches']==20 and qa['mesh_instances']==254
    assert sha(RUN/'native-report.json')==pin['native_qa_sha256']
    captures={}
    for capture in qa['captures']:
        name=capture['name'];path=RUN/(name+'.png')
        assert path.resolve()==Path(capture['path']).resolve() and sha(path)==capture['sha256']
        im=Image.open(path);im.load();assert im.size==(1280,900)
        captures[name]={'path':str(path),'sha256':sha(path),'dimensions':list(im.size),'native_camera':capture['camera']}
    assert len(captures)==13
    restoration={}
    for view in ['overview','glass','corner']:
        a=RUN/(view+'-original.png');b=RUN/(view+'-restored.png');assert a.read_bytes()==b.read_bytes();restoration[view]={'pixel_exact':True,'file_exact':True}
    # Only help text styling changed after the inspected first pass; prove all other
    # rendered pixels are exactly those inspected, not merely similar captures.
    inspected_reuse={}
    for name in captures:
        a=np.array(Image.open(RUN/(name+'.png')));b=np.array(Image.open(OUT/'attempt-03'/(name+'.png')))
        inspected_reuse[name]=bool(np.array_equal(a[:825],b[:825]));assert inspected_reuse[name]
    launcher=json.loads((OUT/'launcher-acceptance-final/report.json').read_text(encoding='utf8'))
    assert launcher['passed'] and launcher['normal_close_and_reopen'] and not launcher['owned_processes_remaining']
    assert launcher['launcher_sha256']==sha(ROOT/'Abrir edificio comercial no Godot.vbs')
    for x in launcher['results']:assert sha(Path(x['capture']))==x['capture_sha256']
    log=(OUT/'attempt-03/import.log').read_text(encoding='utf8',errors='replace');warnings=[x for x in log.splitlines() if x.startswith('WARNING:')]
    assert len(warnings)==18 and all('different UV maps' in w for w in warnings)
    board=Image.new('RGB',(1900,1060),'#edf1f3');d=ImageDraw.Draw(board)
    title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',31);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21)
    d.text((22,16),'Vidro da fachada — inspeção real no Godot 4.7.2 / Forward+',font=title,fill='#203944')
    d.text((22,65),'Mesmo GLB04, câmera e luz no A/B nativo. Material salvo separadamente; sem campanha.',font=font,fill='#34505f')
    ref=Image.open(ROOT/'references/commercial_office_tower/finish-detail/193673a5_image.png').convert('RGB');ref.thumbnail((410,750));board.paste(ref,(22,151));d.text((22,112),'Referência de estilo',font=font,fill='#203944')
    for x,name,label in [(470,'glass-original','Antes — vidro original importado'),(1180,'glass-new','Depois — material nativo')]:
        im=Image.open(RUN/(name+'.png')).convert('RGB').crop((250,170,1260,825));im.thumbnail((690,500));board.paste(im,(x,151));d.text((x,112),label,font=font,fill='#203944')
    notes=['Novo vidro remove o véu uniforme; o interior fica mais legível e também mais exposto.', 'Reflexos ainda simples. Não é réplica fotorrealista nem paridade de cor com o visualizador web.', '555 verificações nativas sem falhas; comparação/restauração e controles exercitados.', '13 capturas reais. Atalho nativo testado, fechado normalmente e reaberto.', 'Ressalva: o importador usou UV da cor nos mapas de normal/rugosidade do revestimento.', 'Isso afeta o entorno do vidro; correção desse mapeamento ainda não foi feita.', 'GLB original e campanha preservados. Aparência humana e integração continuam pendentes.']
    y=645
    for text in notes:d.text((470,y),text,font=small,fill='#34505f');y+=42
    board.save(board_path);Image.open(board_path).load()
    snapshot=OUT/'source-final';snapshot.mkdir(exist_ok=False)
    for p in HERE.iterdir():
        if p.is_file() and p.suffix in ['.py','.gd','.gdshader']:shutil.copy2(p,snapshot/p.name)
    sources={str(p):sha(p) for p in HERE.iterdir() if p.is_file() and p.suffix in ['.py','.gd','.gdshader']}
    report={'status':'native inspection verified with import caveat','native_project':str(PROJECT),'model_sha256':sha(PROJECT/'model.glb'),'native_sources':pin['source_files'],'tooling_sources':sources,'native_engine':qa['engine'],'renderer':qa['renderer'],'gpu':'AMD Radeon RX6600, Vulkan1.4.315 measured graphics.log','native_checks':qa['count'],'native_failures':qa['failures'],'test_scope':'Inspection UI, shader/runtime, exact geometry-array preservation and binding restoration; not gameplay or capsule traversal','mesh_instances':qa['mesh_instances'],'selected_glass_batches':20,'selected_materials':['FacadeGlass','CornerGlass'],'captures':captures,'restoration':restoration,'parent_inspected_prior_regions_reused_exact':inspected_reuse,'launcher':str(ROOT/'Abrir edificio comercial no Godot.vbs'),'launcher_acceptance':str(OUT/'launcher-acceptance-final/report.json'),'native_report':str(RUN/'native-report.json'),'native_report_sha256':sha(RUN/'native-report.json'),'native_controller':str(RUN/'state.json'),'known_import_warnings':{'count':len(warnings),'classes':sorted(set(warnings)),'status':'unfixed; base-color UV used for coat normal/roughness; no full material parity claim','initial_import_log':str(OUT/'attempt-03/import.log')},'comparison':{'path':str(board_path),'sha256':sha(board_path)},'native_material':str(PROJECT/'facade_glass.tres'),'native_shader':str(PROJECT/'facade_glass.gdshader'),'visual_scope':'Glass contrast/depth change reproduced natively; simplified sky reflections, interior geometry and coating shading remain limited','original_GLTF_model_unchanged':True,'original_web_launcher_unchanged':True,'protected':preserved,'old_ready_status':'READY-native-pending.json and attempt01/02 are historical, superseded by this delivery and current-native07.json','human_appearance_approved':False,'photorealism_complete':False,'campaign_integrated':False,'regression_general_executed_for_this_task':False,'owned_processes_remaining':[]}
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    current={'status':report['status'],'report':str(report_path),'report_sha256':sha(report_path),'project':str(PROJECT),'launcher':report['launcher'],'model_sha256':report['model_sha256'],'native_checks':qa['count'],'native_failures':0,'human_appearance_approved':False}
    (OUT/'current-native07.json').write_text(json.dumps(current,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(current,ensure_ascii=False))
if __name__=='__main__':main()
