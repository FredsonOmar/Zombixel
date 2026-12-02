"""100 firstwindow wholeframe and elevated sill A/B boards, no retouch."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'window-sill100'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert sha(c['reference'])==c['reference_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
items=[('Vídeo — referência ampliada',Path(c['reference']),(225,408,309,545))];manifests=[]
for label,path in [('Antes — versão 99',BASE/'window-frame99/captures/after/detail/manifest.json'),('Agora — versão 100',OUT/'captures/after/detail/manifest.json')]:
    m=json.loads(path.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];items.append((label,Path(r['path']),(395,80,905,785)));manifests.append(m)
a,b=[m['record']['renders'][0] for m in manifests];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert manifests[0]['lighting']==manifests[1]['lighting']
board=Image.new('RGB',(1200,760),(244,243,239));draw=ImageDraw.Draw(board);draw.text((18,12),'Mesma janela — caimento e borda do peitoril 100',font=font,fill=(25,28,29));rows=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop)
    factor=min(365/im.width,600/im.height);image=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
    x=15+400*i;draw.text((x,53),label,font=font,fill=(30,35,36));board.paste(image,(x+(370-image.width)//2,91+(600-image.height)//2));rows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[image.width,image.height]})
draw.text((18,706),'Peitoril com topo inclinado e frente mais fina, dentro dos mesmos limites externos.',font=small,fill=(48,52,54))
draw.text((18,734),'Vidros e caixilhos preservados. Seção aproximada; mesmo A/B, câmera diferente do vídeo.',font=small,fill=(48,52,54))
main=OUT/'comparacao-peitoril100.jpg';assert not main.exists();board.save(main,quality=94,subsampling=0)
zoom=Image.new('RGB',(1200,570),(244,243,239));draw=ImageDraw.Draw(zoom);draw.text((18,12),'Vista elevada de inspeção — peitoril real reimportado',font=font,fill=(25,28,29));zr=[];zm=[]
for i,(case,label) in enumerate((('before','Antes — versão 99'),('after','Agora — versão 100'))):
    p=OUT/'captures'/case/'sill_detail/manifest.json';m=json.loads(p.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];zm.append(m)
    crop=(30,200,1170,810)
    with Image.open(r['path']) as im:im.load();im=im.convert('RGB').crop(crop).resize((570,305),Image.Resampling.LANCZOS)
    x=15+i*600;draw.text((x,64),label,font=font,fill=(30,35,36));zoom.paste(im,(x,107));zr.append({'label':label,'source':r['path'],'sha256':r['sha256'],'crop':crop,'resized':[570,305]})
draw.text((18,448),'Mudança geométrica: queda suave do topo, faixa frontal mais fina e canto inferior chanfrado.',font=small,fill=(48,52,54))
draw.text((18,479),'Sem nova textura ou alteração de cor. A vista elevada mostra o caimento; não é a câmera do vídeo.',font=small,fill=(48,52,54))
draw.text((18,510),'Medidas autorais de aparência, sem afirmar drenagem funcional ou construção oculta.',font=small,fill=(48,52,54))
a,b=[m['record']['renders'][0] for m in zm];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert zm[0]['lighting']==zm[1]['lighting']
close=OUT/'detalhe-peitoril100.jpg';assert not close.exists();zoom.save(close,quality=94,subsampling=0)
f=OUT/'board100.json';assert not f.exists();f.write_text(json.dumps({'boards':[{'path':str(main),'sha256':sha(main),'dimensions':board.size,'items':rows},{'path':str(close),'sha256':sha(close),'dimensions':zoom.size,'items':zr}],'scope':'99wholewindowbaselinecapture reusedafterhash/camera/lightchecks. 100wholewindow and99/100elevatedsill actualnewGLBrenders. Croppedresizedonly, no repaint/photo-texture. Elevatedviewpresentationnotreferenceview.'},indent=2,ensure_ascii=False),encoding='utf-8');print('SILL100_BOARDS',main,close)
