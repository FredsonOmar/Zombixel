"""Create delivery evidence from verified bytes, scoped lifecycle readback."""
from pathlib import Path
import hashlib,json,psutil
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    views=['overview','entrance','lobby','office','stairs','roof']
    matches={v:sha(OUT/'browser-qa-02'/(v+'.png'))==sha(OUT/'browser-qa-canonical-03'/(v+'.png')) for v in views}
    owned=[]
    for process in psutil.process_iter(['pid','name','cmdline']):
        try:
            if process.info['name'].lower() not in ['python.exe','pythonw.exe','msedge.exe']:continue
            cmd=' '.join(process.info['cmdline'] or []).replace(chr(92),'/').lower()
            if '/ferramentas/commercial_office_tower/review.py' in cmd or '/output/commercial-office-tower/browser-profile' in cmd:owned.append({'pid':process.pid,'name':process.info['name']})
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    assert not owned,owned
    src=Path('C:/Users/Freds/output/commercial-office-tower/build_local_20261117_a.log')
    if src.is_file():
        assert not src.is_symlink();inc=OUT/'incident-archive';inc.mkdir(exist_ok=True)
        dst=inc/'misplaced-worker-build.log';assert not dst.exists();digest=sha(src);src.rename(dst);assert not src.exists() and sha(dst)==digest
    canvas=Image.new('RGB',(1700,1300),'#e8eef2');draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
    draw.text((30,20),'Edifício comercial — 30 pavimentos | primeira versão para revisão',fill='#203640',font=font)
    hero=Image.open(OUT/'browser-qa-canonical-03/overview.png').convert('RGB').crop((545,145,900,880));hero.thumbnail((510,1120));canvas.paste(hero,(35,100));draw.text((40,70),'Torre completa',fill='#203640',font=small)
    for view,label,x,y in [('entrance','Entrada',560,75),('office','Escritório tipo',1130,75),('lobby','Lobby',560,640),('roof','Cobertura',1130,640)]:
        im=Image.open(OUT/'browser-qa-canonical-03'/(view+'.png')).convert('RGB').crop((65,145,1375,900));im.thumbnail((535,510));canvas.paste(im,(x,y+35));draw.text((x,y),label,fill='#203640',font=small)
    draw.text((35,1245),'Modelagem local por script. Portas abertas/estáticas; elevadores sem simulação. Sem integração ao jogo.',fill='#334f60',font=small)
    board=OUT/'Previa edificio comercial.png';assert not board.exists();canvas.save(board);Image.open(board).load()
    canonical=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial.glb'
    pointer=json.loads((ROOT/'ferramentas/commercial_office_tower/current.json').read_text(encoding='utf8'));assert sha(canonical)==pointer['sha256']
    sizes={'html':(OUT/'review.html').stat().st_size,'runtime':(OUT/'review-runtime.js').stat().st_size,'vendor_reused':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'glb':canonical.stat().st_size}
    report={'asset_id':'commercial_office_tower','sha256':sha(canonical),'canonical_browser_qa':'browser-qa-canonical-03/report.json','preview_hash_matches_prior_inspection':matches,'new_board':{'path':str(board),'sha256':sha(board)},'viewer_owned_processes_remaining':owned,'sizes_bytes':sizes,'preservation':json.loads((OUT/'preservation-result.json').read_text(encoding='utf8')),'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'human_appearance_approval':False,'engine_validation':'pending, central pause preserved','gameplay_integrated':False}
    (OUT/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
