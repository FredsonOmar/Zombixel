"""106 real projecting sill fixed-camera A/B and lower reference crop."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment106'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
records=[]
for path in (BASE/'environment105/capture/manifest.json',OUT/'capture/manifest.json'):
    m=json.loads(path.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,r))
a,b=[row for m,row in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[0][0]['lighting']==records[1][0]['lighting']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1200,570),(244,243,239));d=ImageDraw.Draw(board);items=[]
for i,(label,row) in enumerate((('Antes105 — borda recuada',a),('Agora106 — peitoril projetado',b))):
    with Image.open(row['path']) as im:im.load();im=im.convert('RGB').resize((576,432),Image.Resampling.LANCZOS)
    x=12+600*i;d.text((x,14),label,font=font,fill=(28,33,35));board.paste(im,(x,56));items.append({'label':label,**row,'display_size':[576,432]})
d.text((18,510),'Mesma câmera e iluminação. Projeção física corrigida; folhas, parede e materiais preservados.',font=small,fill=(43,48,50));d.text((18,540),'Dimensões autorais. A forma das pontas e a mancha abaixo ainda não reproduzem a referência.',font=small,fill=(43,48,50))
p=OUT/'comparacao-peitoril106.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
sill=[]
for case in ('before','after'):
    mf=OUT/'captures-sill'/case/'manifest.json';m=json.loads(mf.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];sill.append((m,row))
assert sill[0][1]['camera_xyz']==sill[1][1]['camera_xyz'] and sill[0][1]['target_xyz']==sill[1][1]['target_xyz'];assert sill[0][0]['lighting']==sill[1][0]['lighting']
ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png';detail=Image.new('RGB',(1200,420),(244,243,239));dd=ImageDraw.Draw(detail);detailitems=[]
for i,(label,path,crop) in enumerate((('Referência — peitoril e parede',ref,(0,1200,887,1774)),('Antes105 — vista elevada',Path(sill[0][1]['path']),(20,280,1195,705)),('Agora106 — vista elevada',Path(sill[1][1]['path']),(20,280,1195,705)))):
    with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop)
    scale=min(378/im.width,290/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=11+400*i;dd.text((x,15),label,font=small,fill=(28,33,35));detail.paste(im,(x+(378-im.width)//2,52+(290-im.height)//2));detailitems.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
dd.text((18,368),'105 e106 têm câmera/luz iguais. Referência com perspectiva e iluminação diferentes.',font=small,fill=(43,48,50));dd.text((18,397),'Corrigida a projeção e mantido o encaixe traseiro. Sem ferragens ocultas ou função de drenagem validada.',font=small,fill=(43,48,50))
p2=OUT/'detalhe-peitoril106.jpg';assert not p2.exists();detail.save(p2,quality=95,subsampling=0)
html=OUT/'mostrar-peitoril106.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+alt+'" src="data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')+'">' for path,alt in ((p,'Antes105 e agora106, projeção do peitoril'),(p2,'Referência e detalhe elevado antes depois')))+'</html>',encoding='utf-8')
receipt=OUT/'board106.json';assert not receipt.exists();receipt.write_text(json.dumps({'boards':[{'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':items},{'path':str(p2),'sha256':sha(p2),'dimensions':detail.size,'inputs':detailitems}],'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'Baseline105generalhashverifiedreused/new106general+105106elevatedreimportedGLBcaptures. No image recolor/warping; referencepose/lightunmatched, notmeasurement.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT106_BOARDS',p,p2,html)
