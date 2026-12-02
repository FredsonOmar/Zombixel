"""108 actual leading fold/endcorners, fixed-camera AB, reference limits explicit."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment108'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def record(path):
    m=json.loads(path.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];return m,r


def pair(paths):
    rec=[record(p) for p in paths];a,b=[r for m,r in rec];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'] and rec[0][0]['lighting']==rec[1][0]['lighting'];return rec


def make(filename,size,items,footers,max_image_height):
    board=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(board);rows=[];column=size[0]//len(items)
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=small)[2]<column-22
        with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop) if crop else im.convert('RGB')
        scale=min((column-24)/im.width,max_image_height/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=12+i*column;d.text((x,15),label,font=small,fill=(28,33,35));board.paste(im,(x+(column-24-im.width)//2,52+(max_image_height-im.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
    for j,line in enumerate(footers):
        assert d.textbbox((0,0),line,font=small)[2]<size[0]-36;d.text((18,size[1]-60+29*j),line,font=small,fill=(43,48,50))
    p=OUT/filename;assert not p.exists();board.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows}


sill=pair([OUT/'captures-sill'/case/'manifest.json' for case in ('before','after')]);general=pair([BASE/'environment107/capture/manifest.json',OUT/'capture/manifest.json']);ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png'
boards=[make('comparacao-borda108.jpg',(1200,350),[(label,Path(sill[i][1]['path']),(20,300,1195,710)) for i,label in enumerate(('Antes107 — borda reta e cantos vivos','Agora108 — dobra e cantos arredondados'))],['Mesmo modelo reimportado em cada revisão; câmera e luz iguais. Só a geometria do peitoril mudou.','Ganho localizado no detalhe. Raios autorais; não são medidas recuperadas da foto nem ferragens reais.'],220),make('detalhe-ponta108.jpg',(1200,365),[('Referência — ponta direita',ref,(650,1320,887,1530)),('Antes107 — ponta do modelo',Path(sill[0][1]['path']),(900,365,1199,590)),('Agora108 — mesmo recorte',Path(sill[1][1]['path']),(900,365,1199,590))],['Referência com perspectiva/luz diferentes; contorno mais suave, mas terminal completo ainda não reproduzido.','Mantidas cor107 e folhas aprovadas. Não foram inventadas tampas separadas ou fixações ocultas.'],235),make('contexto-borda108.jpg',(1200,570),[(label,Path(general[i][1]['path']),None) for i,label in enumerate(('Antes107 — contexto','Agora108 — contexto'))],['Mesma câmera e iluminação. Mudança sutil no geral, mais legível na vista elevada acima.','Reboco ainda frio/regular e encontro com o terminal da referência continuam diferentes.'],432)]
html=OUT/'mostrar-borda108.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8')
p=OUT/'board108.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'ThreecurrentGLBreimportcaptures:107/108elevated+108general. Baseline107generalhashverifiedreused; nocropcolorcorrection/referencewarp. Approximatedvisibleleadingfold/endcontouronly;fullterminaldetailunresolved.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT108_BOARDS',[b['path'] for b in boards],html)
