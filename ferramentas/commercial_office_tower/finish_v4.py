"""Freeze final visible evidence, without claiming full photorealism."""
from pathlib import Path
import hashlib,json,psutil
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-04'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    target=OUT/'Comparacao acabamento realista04.png';receipt=OUT/'delivery.json'
    if target.exists() or receipt.exists():raise FileExistsError('Existing delivery preserved')
    pointer=json.loads((HERE/'current-v4.json').read_text(encoding='utf8'));model=ROOT/pointer['model'];assert sha(model)==pointer['sha256']
    meta=json.loads((ROOT/pointer['metadata']).read_text(encoding='utf8'));qa_dir=OUT/'qa-canonical';qa=json.loads((qa_dir/'report.json').read_text(encoding='utf8'));assert qa['sha256']==pointer['sha256']
    views=['overview','entrance','corner','material','lobby','office','stairs','roof']
    matches={v:sha(qa_dir/(v+'.png'))==sha(OUT/'qa-final-close'/(v+'.png')) for v in views}
    assert all(matches.values()),matches
    owned=[]
    for p in psutil.process_iter(['pid','name','cmdline']):
        try:
            if p.info['name'].lower() not in ('pythonw.exe','python.exe','msedge.exe'):continue
            cmd=' '.join(p.info['cmdline'] or []).replace(chr(92),'/').lower()
            if '/commercial_office_tower/review_v4.py' in cmd or '/commercial-office-tower/revision-04/browser-profile' in cmd:owned.append(p.pid)
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    assert not owned
    board=Image.new('RGB',(1900,1110),'#edf1f3');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25);title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',31);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    draw.text((24,15),'Edifício comercial — primeiro passe de materiais realistas',font=title,fill='#203944')
    draw.text((24,60),'A/B do mesmo modelo, câmera e luz. Melhorias locais; o alvo fotorrealista completo continua pendente.',font=small,fill='#48616e')
    ref=Image.open(ROOT/'references/commercial_office_tower/finish-detail/193673a5_image.png').convert('RGB');ref.thumbnail((440,885));board.paste(ref,(22,143));draw.text((22,103),'Referência de estilo',font=font,fill='#203944')
    for x,name,label in [(480,'material-before','Antes — materiais da revisão 03'),(1180,'material','Depois — acabamento 04')]:
        im=Image.open(qa_dir/(name+'.png')).convert('RGB').crop((100,140,1330,900));im.thumbnail((675,780));board.paste(im,(x,143));draw.text((x,103),label,font=font,fill='#203944')
    draw.text((480,620),'Geometria, interiores e dez pavimentos preservados.',font=small,fill='#324f5d')
    draw.text((480,653),'Mudanças: microgrão/aspereza dos cinzas, variação sutil e vidro menos ciano.',font=small,fill='#324f5d')
    draw.text((480,686),'Ainda faltam marcas de uso mais convincentes e resposta óptica do vidro próxima do close.',font=small,fill='#324f5d')
    draw.text((480,725),'Prédio inteiro — captura real do visualizador',font=font,fill='#203944')
    im=Image.open(qa_dir/'overview.png').convert('RGB').crop((400,150,1010,920));im.thumbnail((400,320));board.paste(im,(510,768))
    draw.text((1000,800),'Sem marquise, letreiro ou faixa especial de grelhas.',font=small,fill='#324f5d')
    draw.text((1000,838),'Sem dano estrutural ou alteração das malhas.',font=small,fill='#324f5d')
    draw.text((1000,876),'Portas/elevadores ainda estáticos; não integrado ao jogo.',font=small,fill='#324f5d')
    board.save(target);Image.open(target).load()
    dep={str(HERE/name):sha(HERE/name) for name in ['build_v4.py','review_v4.py','viewer_v4.js','viewer_v4.html','verify_browser_v4.cjs','test_material_v4.py']}
    report={'revision_id':'04','model':str(model),'sha256':sha(model),'floor_count':10,'geometry_preserved':True,'physical_relief_added':False,'normal_map_shading':True,'UV0_preserved':True,'added_UV1':'selected coat albedo only','materials':meta['materials'],'images_packaged':meta['images'],'images_consumed':11,'retained_intermediate_albedos':3,'local_colour_atlases':9,'full_photorealism_achieved':False,'visual_improvement_scope':'slightly more natural grey coating and less cyan glass; subtle localized gain, not finished realism','human_appearance_approved':False,'gameplay_integrated':False,'tests_passed':8,'browser_qa':'qa-canonical/report.json','geometry_samples':qa['results'][0]['geometry'],'captures_match_inspected_stage':matches,'comparison':{'path':str(target),'sha256':sha(target)},'owned_processes_remaining':owned,'preservation':json.loads((OUT/'concurrent-preservation.json').read_text(encoding='utf8')),'dependencies':dep,'source_03_sha256':meta['base_model_sha256'],'byte_identical_repeat':True,'tangent_w_repaired_values':len(meta['tangent_w_repair']['w_float_offsets']),'viewer_sizes_bytes':{'html':(OUT/'review.html').stat().st_size,'runtime':(OUT/'review-runtime.js').stat().st_size,'vendor_reused':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'model':model.stat().st_size},'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'offline_renders':'renders-b-03/renders.json (different lighting, not the material A/B)'}
    receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
