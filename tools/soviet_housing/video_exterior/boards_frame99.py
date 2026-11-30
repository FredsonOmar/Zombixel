"""99 frame detail boards: hashverified98baseline reused, actual99capture."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'window-frame99'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert sha(c['reference'])==c['reference_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
items=[('Vídeo — referência ampliada',Path(c['reference']),(225,408,309,545))];manifests=[]
for label,path in [('Antes — versão 98',BASE/'window-first98/captures/after/detail/manifest.json'),('Agora — versão 99',OUT/'captures/after/detail/manifest.json')]:
    m=json.loads(path.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];items.append((label,Path(r['path']),(395,80,905,785)));manifests.append(m)
a,b=[m['record']['renders'][0] for m in manifests];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert manifests[0]['lighting']==manifests[1]['lighting']
board=Image.new('RGB',(1200,760),(244,243,239));draw=ImageDraw.Draw(board);draw.text((18,12),'Mesma janela — contornos e rebaixos 99',font=font,fill=(25,28,29));rows=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop)
    factor=min(365/im.width,600/im.height);image=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
    x=15+400*i;draw.text((x,53),label,font=font,fill=(30,35,36));board.paste(image,(x+(370-image.width)//2,91+(600-image.height)//2));rows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[image.width,image.height]})
draw.text((18,706),'Oito perfis com degrau real ao redor dos dois panos; vidros 98 e vão preservados.',font=small,fill=(48,52,54))
draw.text((18,734),'Mesma câmera/luz no A/B; diferentes do vídeo. Seção e medidas são aproximações autorais.',font=small,fill=(48,52,54))
boardpath=OUT/'comparacao-caixilho99.jpg';assert not boardpath.exists();board.save(boardpath,quality=94,subsampling=0)
zoom=Image.new('RGB',(1140,440),(244,243,239));draw=ImageDraw.Draw(zoom);draw.text((18,12),'Detalhe superior — segunda linha e degrau do perfil',font=font,fill=(25,28,29));zoomrows=[]
for i,(label,p,_) in enumerate(items[1:]):
    crop=(500,135,825,340)
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop).resize((535,337),Image.Resampling.LANCZOS)
    x=15+i*570;draw.text((x,52),label,font=font,fill=(30,35,36));zoom.paste(im,(x,85));zoomrows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[535,337]})
z=OUT/'detalhe-caixilho99.jpg';assert not z.exists();zoom.save(z,quality=94,subsampling=0)
f=OUT/'board99.json';assert not f.exists();f.write_text(json.dumps({'boards':[{'path':str(boardpath),'sha256':sha(boardpath),'dimensions':board.size,'items':rows},{'path':str(z),'sha256':sha(z),'dimensions':zoom.size,'items':zoomrows}],'scope':'Baseline98capturehash/camera/lightverifiedandreused; new99actualclosedGLBrender. Croppedresizedonly, no retouch/photo-texture or claims of exactreferencecamera.'},indent=2,ensure_ascii=False),encoding='utf-8');print('FRAME99_BOARDS',boardpath,z)
