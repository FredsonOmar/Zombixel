"""119 ambient-fill diagnostic; same118model, no new material."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment119';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def row(p):
    m=json.loads(p.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];return r


def make(name,size,items,footers,height):
    im=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(im);column=size[0]//len(items);rows=[]
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=font)[2]<column-22
        with Image.open(path) as src:src.load();src=src.convert('RGB');src=src.crop(crop) if crop else src
        s=min((column-24)/src.width,height/src.height);src=src.resize((round(src.width*s),round(src.height*s)),Image.Resampling.LANCZOS);d.text((12+i*column,15),label,font=font,fill=(28,33,35));im.paste(src,(12+i*column+(column-24-src.width)//2,52+(height-src.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_dimensions':src.size})
    for i,text in enumerate(footers):assert d.textbbox((0,0),text,font=font)[2]<size[0]-36;d.text((18,size[1]-60+29*i),text,font=font,fill=(43,48,50))
    p=OUT/name;assert not p.exists();im.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':size,'inputs':rows}


grain=[row(OUT.parent/'environment118/capture-grain/after/manifest.json'),row(OUT/'capture-grain/manifest.json')];general=[row(OUT.parent/'environment118/capture-general/after/manifest.json'),row(OUT/'capture-general/manifest.json')]
for a,b in (grain,general):assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz']
ref=Path(json.loads((OUT/'claim.json').read_text())['reference']);boards=[make('detalhe-ambiente119.jpg',(1200,700),[('Referência — outra luz/perspectiva',ref,(700,450,887,1150)),('118 — ambiente 0,25',Path(grain[0]['path']),(500,0,1200,900)),('119 — ambiente 0,08',Path(grain[1]['path']),(500,0,1200,900))],['Mesmo modelo118 e materiais. Mudou só a luz ambiente de 0,25 para 0,08; sol e câmera mantidos.','Diagnóstico: mais contraste não significa grão corrigido nem iluminação real da foto recuperada.'],560),make('contexto-ambiente119.jpg',(1200,570),[('118 — luz ambiente 0,25',Path(general[0]['path']),None),('119 — menos luz ambiente',Path(general[1]['path']),None)],['Janela de correr e perfil do peitoril aprovados foram preservados integralmente.','Somente um ensaio de apresentação: nenhuma mudança na iluminação do jogo ou no material.'],432)]
p=OUT/'mostrar-ambiente119.html';assert not p.exists();p.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8');q=OUT/'boards119.json';assert not q.exists();q.write_text(json.dumps({'boards':boards,'preview':str(p),'preview_sha256':sha(p),'same_camera_model_sun_exposure':True,'same_ambient_light':False,'actual119grain_andgeneral_reimports':True,'before118grain_andgeneral_reused_by_hash':True},indent=2,ensure_ascii=False),encoding='utf-8');print('FILL119_BOARDS_OK',p)
