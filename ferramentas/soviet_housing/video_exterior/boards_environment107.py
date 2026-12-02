"""107 visible color-only trial, fixed-camera A/B and reference comparison."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment107'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
records=[]
for path in (BASE/'environment106/capture/manifest.json',OUT/'capture/manifest.json'):
    m=json.loads(path.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,row))
a,b=[row for m,row in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[0][0]['lighting']==records[1][0]['lighting']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1200,570),(244,243,239));d=ImageDraw.Draw(board);items=[]
for i,(label,row) in enumerate((('Antes106 — parede uniforme abaixo',a),('Agora107 — escurecimento local',b))):
    with Image.open(row['path']) as im:im.load();im=im.convert('RGB').resize((576,432),Image.Resampling.LANCZOS)
    assert d.textbbox((0,0),label,font=font)[2]<576;x=12+600*i;d.text((x,14),label,font=font,fill=(28,33,35));board.paste(im,(x,56));items.append({'label':label,**row,'display_size':[576,432]})
d.text((18,510),'Mesma câmera e iluminação. Só a cor da área sob o peitoril mudou; geometria e relevo preservados.',font=small,fill=(43,48,50));d.text((18,540),'Aproximação visual: a foto não permite separar com certeza a contribuição de sombra e material.',font=small,fill=(43,48,50))
p=OUT/'comparacao-area-inferior107.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png';detail=Image.new('RGB',(1200,345),(244,243,239));dd=ImageDraw.Draw(detail);details=[]
for i,(label,path,crop) in enumerate((('Referência — área inferior',ref,(25,1360,887,1774)),('Antes106 — recorte do render',Path(a['path']),(345,650,1035,900)),('Agora107 — mesmo recorte',Path(b['path']),(345,650,1035,900)))):
    with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop)
    scale=min(378/im.width,208/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=11+400*i;dd.text((x,15),label,font=small,fill=(28,33,35));detail.paste(im,(x+(378-im.width)//2,52+(208-im.height)//2));details.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
dd.text((18,286),'Textura autoral, sem pixels da referência. Causa física e limite inferior real não determinados.',font=small,fill=(43,48,50));dd.text((18,317),'Referência em outra perspectiva/luz; pontas do peitoril, granulação e outras bordas seguem pendentes.',font=small,fill=(43,48,50))
p2=OUT/'detalhe-area-inferior107.jpg';assert not p2.exists();detail.save(p2,quality=95,subsampling=0)
html=OUT/'mostrar-area-inferior107.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+alt+'" src="data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')+'">' for path,alt in ((p,'Antes106 e agora107, região abaixo do peitoril'),(p2,'Referência e mesmo detalhe inferior antes depois')))+'</html>',encoding='utf-8')
receipt=OUT/'board107.json';assert not receipt.exists();receipt.write_text(json.dumps({'boards':[{'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':items},{'path':str(p2),'sha256':sha(p2),'dimensions':detail.size,'inputs':details}],'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'Baseline106hashverifiedreused, new107actualGLBreimport. Color-onlyartisticbelow-sillhypothesis; photographicphysicalcauseunresolved, nopixelcopy/referencewarp.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT107_BOARDS',p,p2,html)
