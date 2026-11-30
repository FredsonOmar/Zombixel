"""104 return-finish A/B and reference at visible opening, no retouch."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment104'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();records=[]
for path in (BASE/'environment103/capture/manifest.json',OUT/'capture/manifest.json'):
    m=json.loads(path.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,r))
a,b=[r for m,r in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[0][0]['lighting']==records[1][0]['lighting']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1200,710),(244,243,239));draw=ImageDraw.Draw(board);rows=[]
ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png'
inputs=[('Referência — lateral e topo',ref,(600,60,887,1420)),('Antes103 — rebaixo cinza',Path(a['path']),(790,94,910,750)),('Agora104 — acabamento claro',Path(b['path']),(790,94,910,750))]
for i,(label,path,crop) in enumerate(inputs):
    with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop)
    scale=min(370/im.width,555/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=15+400*i;draw.text((x,15),label,font=small,fill=(28,33,35));board.paste(im,(x+(370-im.width)//2,58));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'resize':im.size})
draw.text((18,634),'103 e104: mesma câmera e iluminação; só o material existente do rebaixo foi alterado.',font=small,fill=(43,48,50));draw.text((18,665),'Referência com outra perspectiva/luz. Bordas físicas do reboco e peitoril continuam pendentes.',font=small,fill=(43,48,50));p=OUT/'detalhe-rebaixo104.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
overview=Image.new('RGB',(1200,530),(244,243,239));d=ImageDraw.Draw(overview);overviewrows=[]
for i,(label,row) in enumerate((('Antes103',a),('Agora104',b))):
    im=Image.open(row['path']);im.load();im=im.convert('RGB').resize((576,432),Image.Resampling.LANCZOS);x=12+600*i;d.text((x,14),label,font=font,fill=(28,33,35));overview.paste(im,(x,55));overviewrows.append({'label':label,**row})
d.text((18,501),'Folhas aprovadas, reboco103, profundidade, peitoril e iluminação preservados.',font=small,fill=(43,48,50));p2=OUT/'comparacao-rebaixo104.jpg';assert not p2.exists();overview.save(p2,quality=95,subsampling=0)
html=OUT/'mostrar-rebaixo104.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+alt+'" src="data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')+'">' for path,alt in ((p2,'Antes e agora104, rebaixo da janela'),(p,'Referência e detalhe103104')))+'</html>',encoding='utf-8')
receipt=OUT/'board104.json';assert not receipt.exists();receipt.write_text(json.dumps({'boards':[{'path':str(p2),'sha256':sha(p2),'dimensions':overview.size,'inputs':overviewrows},{'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows}],'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'Baseline103capturehashverifiedreused/current104realGLBreimport; referencewithunmatchedcamera/light. Noimagecolorretouch.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT104_BOARDS',p,p2,html)
