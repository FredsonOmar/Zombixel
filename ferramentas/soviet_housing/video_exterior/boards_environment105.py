"""105 real-geometry upper edge comparison, inspected source crops."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment105'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
paths=[OUT/'initial-spaced-peaks105/captures-edge/before/manifest.json',OUT/'captures-edge/after/manifest.json'];records=[]
for p in paths:
    m=json.loads(p.read_text());row=dict(m['record']['renders'][0])
    if p==paths[0]:row['path']=str(p.parent/Path(row['path']).name)
    assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];records.append((m,row))
a,b=[r for m,r in records];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert records[0][0]['lighting']==records[1][0]['lighting']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1100,600),(244,243,239));draw=ImageDraw.Draw(board);inputs=[]
for label,row,y in [('Antes104 — borda reta',a,10),('Agora105 — pequenas quebras na geometria',b,277)]:
    draw.text((14,y),label,font=font,fill=(28,33,35));crop=(65,345,1140,555);im=Image.open(row['path']);im.load();assert im.size==(1200,900);im=im.convert('RGB').crop(crop);board.paste(im,(12,y+40));inputs.append({'label':label,'path':row['path'],'sha256':row['sha256'],'crop':crop,'resize':None})
draw.text((14,552),'Mesmo enquadramento e luz. Mudança física só na aresta superior; folhas e materiais preservados.',font=small,fill=(43,48,50));draw.text((14,579),'Irregularidade autoral contida; não são medidas recuperadas nem lascas copiadas da referência.',font=small,fill=(43,48,50));p=OUT/'comparacao-aresta105.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png';overview=Image.new('RGB',(1100,620),(244,243,239));d=ImageDraw.Draw(overview);refrows=[]
for i,(label,path,crop) in enumerate((('Referência — contorno superior',ref,(0,0,887,430)),('Modelo105 — detalhe atual',Path(b['path']),(65,230,1140,750)))):
    im=Image.open(path);im.load();im=im.convert('RGB').crop(crop);scale=min(520/im.width,510/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=14+i*550;d.text((x,15),label,font=font,fill=(28,33,35));overview.paste(im,(x+(520-im.width)//2,60+(510-im.height)//2));refrows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'resize':im.size})
d.text((14,582),'Perspectivas e iluminação da referência diferentes. Relevo, cor e demais bordas ainda aproximados.',font=small,fill=(43,48,50));p2=OUT/'referencia-aresta105.jpg';assert not p2.exists();overview.save(p2,quality=95,subsampling=0)
html=OUT/'mostrar-aresta105.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1100px;height:auto}</style>'+''.join('<img alt="'+alt+'" src="data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')+'">' for path,alt in ((p,'Antes104 agora105 aresta superior'),(p2,'Referência e modelo105 detalhe superior')))+'</html>',encoding='utf-8')
receipt=OUT/'board105.json';assert not receipt.exists();receipt.write_text(json.dumps({'boards':[{'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':inputs},{'path':str(p2),'sha256':sha(p2),'dimensions':overview.size,'inputs':refrows}],'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'before_capture_reused':str(paths[0]),'scope':'Exactcurrent105GLBreimportand104before, referencecropsnotrepainted. Original105spacedpeaktrialnotshownascurrent; baseline104capturepreservedinitsarchiveandverifiedagainstunchanged104model.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT105_BOARDS',p,p2,html)
