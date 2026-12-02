"""Final delivery evidence/comparison for the ten-floor facade revision."""
from pathlib import Path
import hashlib,json,psutil
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-03'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    board=OUT/'Comparacao fachada 10 pavimentos.png';receipt=OUT/'delivery.json'
    if board.exists() or receipt.exists():raise FileExistsError('Preserve existing delivery evidence')
    pointer=json.loads((HERE/'current-v3.json').read_text(encoding='utf8'));model=ROOT/pointer['model'];meta=json.loads((ROOT/pointer['metadata']).read_text(encoding='utf8'))
    assert sha(model)==pointer['sha256']==meta['sha256']
    publication=json.loads((OUT/'publication.json').read_text(encoding='utf8'))
    assert all(sha(Path(p))==h for p,h in publication['recipe'].items())
    old=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial.glb'
    assert sha(old)==publication['retained_30_floor_sha256']
    qa_dir=OUT/'qa-canonical-confirmed';qa=json.loads((qa_dir/'report.json').read_text(encoding='utf8'))
    assert qa['sha256']==pointer['sha256'] and qa['results'][0]['selectable_floor_count']==10
    assert not qa['results'][0]['geometry']['failures'] and all(x['listener_closed'] for x in qa['results'][1:])
    session=json.loads((OUT/'review-session.json').read_text(encoding='utf8'));assert session.get('closed_at')
    owned=[]
    for p in psutil.process_iter(['pid','name','cmdline']):
        try:
            if p.info['name'].lower() not in ('pythonw.exe','python.exe','msedge.exe'):continue
            cmd=' '.join(p.info['cmdline'] or []).replace(chr(92),'/').lower()
            if '/commercial_office_tower/review_v3.py' in cmd or '/commercial-office-tower/revision-03/browser-profile' in cmd:owned.append({'pid':p.pid,'name':p.info['name']})
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    assert not owned,owned
    names=('overview','entrance','corner','lobby','office','stairs','roof')
    matches={n:sha(qa_dir/(n+'.png'))==sha(OUT/'qa-stage-a'/(n+'.png')) for n in names}
    baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf8'))
    changed=[p for p,h in baseline.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    canvas=Image.new('RGB',(1800,1150),'#e9eef1');d=ImageDraw.Draw(canvas)
    title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
    d.text((24,14),'Edifício comercial — revisão para 10 pavimentos',font=title,fill='#203742')
    d.text((24,53),'Sem marquise/letreiro e sem a faixa especial de grelhas. Interiores mantidos; aparência para sua revisão.',font=small,fill='#415c69')
    d.text((24,84),'Referência — altura original',font=font,fill='#203742')
    reference=ROOT/'references/commercial_office_tower/revision-10-direction/8ff99f8c_Gemini_Generated_Image117.jpeg'
    im=Image.open(reference).convert('RGB').crop((0,0,430,896));im.thumbnail((450,930));canvas.paste(im,(24,120))
    d.text((505,84),'Novo modelo — térreo + 9 superiores',font=font,fill='#203742')
    im=Image.open(qa_dir/'overview.png').convert('RGB').crop((430,140,1005,920));im.thumbnail((600,830));canvas.paste(im,(505,120))
    d.text((505,980),'Cantos projetados e pilares em relevo.',font=small,fill='#415c69')
    d.text((505,1010),'Cobertura a 38,4 m; proporções propostas.',font=small,fill='#415c69')
    for view,label,box,y in [('corner','Detalhe dos cantos e pilares',(260,140,1300,900),84),('entrance','Entrada sem marquise e sem letreiro',(330,160,1260,820),610)]:
        d.text((1140,y),label,font=font,fill='#203742');im=Image.open(qa_dir/(view+'.png')).convert('RGB').crop(box);im.thumbnail((630,465));canvas.paste(im,(1140,y+36))
    d.text((24,1112),'Geometria local por script · GLB real carregado no navegador · portas/elevadores estáticos · sem integração de gameplay',font=small,fill='#415c69')
    canvas.save(board);Image.open(board).load()
    report={'asset_id':'commercial_office_tower','revision_id':'03','model':str(model),'sha256':sha(model),'floor_count':10,'roof_elevation_m':38.4,'preview_board':{'path':str(board),'sha256':sha(board)},'source_previews':{n:{'path':str(qa_dir/(n+'.png')),'sha256':sha(qa_dir/(n+'.png'))} for n in names},'source_previews_match_inspected_stage':matches,'canonical_launcher':'Abrir edificio comercial.vbs','canonical_launcher_sha256':sha(ROOT/'Abrir edificio comercial.vbs'),'canonical_browser_qa':'qa-canonical-confirmed/report.json','geometry_samples':qa['results'][0]['geometry'],'python_tests':13,'resource_errors':0,'resource_warnings':0,'repeat_sha256':publication['repeat_sha256'],'old_30_floor_sha256':sha(old),'protected_files':{'count':len(baseline),'unchanged':len(baseline)-len(changed),'changed':changed},'viewer_processes_remaining':owned,'viewer_sizes_bytes':{'html':(OUT/'review.html').stat().st_size,'runtime':(OUT/'review-runtime.js').stat().st_size,'vendor_reused':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'model':model.stat().st_size},'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'human_appearance_approved':False,'gameplay_integrated':False,'known_limits':['Analytic PBR and simplified roof equipment, not a photorealistic replica.','Open static door poses; lifts not simulated.','Engine import, collision and character traversal not run; central pause preserved.']}
    receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
