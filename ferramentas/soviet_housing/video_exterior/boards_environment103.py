"""103 actual fixed-camera A/B and granular reference detail, no photo paint."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment103'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
paths=[BASE/'equal-window102/environment-comparison/capture/manifest.json',OUT/'capture/manifest.json'];records=[]
for p in paths:
    m=json.loads(p.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,r))
a,b=[x[1] for x in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[0][0]['lighting']==records[1][0]['lighting']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
board=Image.new('RGB',(1200,590),(244,243,239));d=ImageDraw.Draw(board);items=[]
for i,(label,row) in enumerate(zip(('Antes102 — manchas e relevo antigo','Agora103 — reboco granulado'),(a,b))):
    im=Image.open(row['path']);im.load();assert im.size==(1200,900);im=im.convert('RGB').resize((576,432),Image.Resampling.LANCZOS);x=12+600*i;d.text((x,15),label,font=font,fill=(28,33,35));board.paste(im,(x,60));items.append({'label':label,'path':row['path'],'sha256':row['sha256'],'resize':[576,432]})
d.text((18,513),'Mesma câmera e iluminação. Somente acabamento local da parede; nenhuma alteração nas folhas.',font=small,fill=(43,48,50));d.text((18,545),'Bordas do vão, laterais, peitoril e mancha inferior ainda não foram corrigidos nesta etapa.',font=small,fill=(43,48,50))
p=OUT/'comparacao-reboco103.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png';detail=Image.new('RGB',(1200,450),(244,243,239));dd=ImageDraw.Draw(detail);detailitems=[]
for i,(label,path,crop) in enumerate((('Referência — detalhe do reboco',ref,(680,180,887,700)),('Antes102',Path(a['path']),(900,185,1107,705)),('Agora103',Path(b['path']),(900,185,1107,705)))):
    im=Image.open(path);im.load();im=im.convert('RGB').crop(crop);scale=min(370/im.width,330/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=15+400*i;dd.text((x,15),label,font=small,fill=(28,33,35));detail.paste(im,(x+(370-im.width)//2,60));detailitems.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'resize':im.size})
dd.text((18,413),'Referência com luz/escala diferentes. Grão e relevo103 são autorais, não pixels da imagem nem geometria.',font=small,fill=(43,48,50))
p2=OUT/'detalhe-reboco103.jpg';assert not p2.exists();detail.save(p2,quality=95,subsampling=0)
html=OUT/'mostrar-reboco103.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+alt+'" src="data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')+'">' for path,alt in ((p,'Antes102 e agora103, mesmoenquadramento'),(p2,'Detalhes de reboco da referência, antes e agora')) )+'</html>',encoding='utf-8')
receipt=OUT/'board103.json';assert not receipt.exists();receipt.write_text(json.dumps({'boards':[{'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':items},{'path':str(p2),'sha256':sha(p2),'dimensions':detail.size,'inputs':detailitems}],'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'Old102contextreusedhashverified/current103newactualGLBreimport; refcropcomparisononlynotmatchingphotoexposure, no pixelretouch/geometrychange.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT103_BOARDS',p,p2,html)
