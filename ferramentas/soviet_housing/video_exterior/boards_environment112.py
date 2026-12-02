"""112 coarse colour contrast comparison; same111 neutral diagnostic per pair."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment112'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def pair(baseline,mode):
    records=[]
    for p in (baseline,OUT/('capture-'+mode)/'manifest.json'):
        m=json.loads(p.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,row))
    a,b=[row for m,row in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[1][0]['exact_control_except_model_output_and_declared_sky_variant'];return records


def make(filename,size,items,footers,maxheight):
    board=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(board);rows=[];column=size[0]//len(items)
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=small)[2]<column-22
        with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop) if crop else im.convert('RGB')
        scale=min((column-24)/im.width,maxheight/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=12+i*column;d.text((x,15),label,font=small,fill=(28,33,35));board.paste(im,(x+(column-24-im.width)//2,52+(maxheight-im.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
    for j,line in enumerate(footers):
        assert d.textbbox((0,0),line,font=small)[2]<size[0]-36;d.text((18,size[1]-60+29*j),line,font=small,fill=(43,48,50))
    p=OUT/filename;assert not p.exists();board.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows}


grain=pair(BASE/'environment111/capture-grain/manifest.json','neutral-grain');general=pair(BASE/'environment111/capture-general/manifest.json','neutral-general');original=pair(BASE/'environment110/captures-side/after/manifest.json','original-grain');ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png'
boards=[make('detalhe-contraste112.jpg',(1200,700),[('Referência — outra luz/perspectiva',ref,(700,450,887,1150)),('Modelo110 — luz diagnóstica111',Path(grain[0][1]['path']),(500,0,1200,900)),('Modelo112 — mesma luz',Path(grain[1][1]['path']),(500,0,1200,900))],['Só o contraste de cor nos grãos maiores mudou. Geometria, normal, rugosidade e cor média preservados.','Variação autoral, não sombra pintada nem pigmento recuperado. A referência ainda é mais densa e irregular.'],560),make('contexto-contraste112.jpg',(1200,570),[(label,Path(general[i][1]['path']),None) for i,label in enumerate(('Modelo110 — antes, diagnóstico111','Modelo112 — depois, mesma iluminação'))],['Comparação sob o céu neutro diagnóstico111, não reprodução da iluminação real da foto.','Folhas aprovadas, peitoril, bordas e mancha inferior mantidos. Mais contraste não significa realismo completo.'],432),make('controle-luz-original112.jpg',(1200,470),[(label,Path(original[i][1]['path']),(500,50,1200,850)) for i,label in enumerate(('Modelo110 — luz original colorida','Modelo112 — mesma luz original'))],['Controle adicional com a iluminação original110. O contraste não depende apenas de neutralizar o céu.','A dominante azul continua sendo da apresentação; a textura não recebeu um aquecimento geral.'],330)]
html=OUT/'mostrar-contraste112.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8')
p=OUT/'board112.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'same_lighting_camera_per_pair_verified':True,'main_presentation':'111sky-neutralDIAGNOSTICbothsides','extra_control':'110originalcolouredskybothsides','scope':'Threecurrent112actualGLBreimportcaptureswithhashverified110modelsbaselinesunder111neutraland110originalsky. No outputimage recolor/referencewarp. Onlyscopedcoarsealbedotoneschanged;hypotheticalpigmentnotlightingreconstruction.'},indent=2,ensure_ascii=False),encoding='utf-8');print('CONTRAST112_BOARDS',[b['path'] for b in boards],html)
