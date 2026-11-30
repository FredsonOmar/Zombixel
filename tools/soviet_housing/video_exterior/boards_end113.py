"""113 compare visible white end only; excluded reference window and graypiece not targets."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment113';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def record(p):
    m=json.loads(p.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];return m,row


def make(name,size,items,footer,height):
    im=Image.new('RGB',size,(244,243,239));draw=ImageDraw.Draw(im);rows=[];col=size[0]//len(items)
    for i,(label,p,crop) in enumerate(items):
        assert draw.textbbox((0,0),label,font=font)[2]<col-22
        with Image.open(p) as src:src.load();src=src.convert('RGB');src=src.crop(crop) if crop else src
        scale=min((col-24)/src.width,height/src.height);src=src.resize((round(src.width*scale),round(src.height*scale)),Image.Resampling.LANCZOS);draw.text((12+col*i,12),label,font=font,fill=(28,33,35));im.paste(src,(12+col*i+(col-24-src.width)//2,48+(height-src.height)//2));rows.append({'label':label,'path':str(p),'sha256':sha(p),'crop':crop,'display_size':src.size})
    for i,t in enumerate(footer):assert draw.textbbox((0,0),t,font=font)[2]<size[0]-36;draw.text((18,size[1]-60+29*i),t,font=font,fill=(43,48,50))
    p=OUT/name;assert not p.exists();im.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':im.size,'inputs':rows}


before=record(OUT/'capture-end/before/manifest.json');after=record(OUT/'capture-end/after/manifest.json');general=record(OUT/'capture-general/after/manifest.json');base=record(OUT.parent/'environment112/capture-neutral-general/manifest.json')
for a,b in ((before,after),(base,general)):
    assert a[1]['camera_xyz']==b[1]['camera_xyz'] and a[1]['target_xyz']==b[1]['target_xyz']
ref=Path(json.loads((OUT/'claim.json').read_text())['reference'])
boards=[make('detalhe-remate113.jpg',(1200,420),[('Referência — só remate branco',ref,(690,1508,815,1635)),('Antes112 — mesma ponta',Path(before[1]['path']),(530,390,760,640)),('Agora113 — borda externa',Path(after[1]['path']),(530,390,760,640))],['Janela e peça cinza da referência NÃO copiadas. Mudança só no contorno branco direito do peitoril.','Antes/agora com câmera e luz iguais; proporções artísticas, não seção construtiva recuperada.'],285),make('contexto-remate113.jpg',(1200,550),[('Antes112 — conjunto',Path(base[1]['path']),None),('Agora113 — conjunto preservado',Path(general[1]['path']),None)],['Folhas de correr aprovadas e todo o acabamento mantidos. Só a ponta direita branca foi modificada.','Luz neutra diagnóstica111 nos dois lados; efeito pequeno no conjunto, mais visível no close.'],432)]
html=OUT/'mostrar-remate113.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8');p=OUT/'board113.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'same_lighting_camera_per_pair_verified':True,'lighting':'Frozen112neutraldiagnostic111,notreferencephotolight','excluded_reference_features':['windowframe/leafconstruction','graypiece'],'scope':'112/113realGLBreimportwhiteendclose+113general,112generalhashverifiedreused;referencecropwhiteendonly, no modelphoto warp/recolor.'},indent=2,ensure_ascii=False),encoding='utf-8');print('WHITE_END113_BOARDS',[b['path'] for b in boards],html)
