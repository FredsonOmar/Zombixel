"""Reference/96/97 samecamera detail board, no repaint or invented photo views."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'panel-detail97'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert sha(c['reference'])==c['reference_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1125,790),(244,243,239));draw=ImageDraw.Draw(board);draw.text((18,12),'Painel lateral — detalhes 97',font=font,fill=(25,28,29))
items=[('Foto fornecida — recorte',Path(c['reference']),(282,519,408,847))];manifests=[]
for label,manifest in [('Antes — versão 96',BASE/'intercom-panel96/captures/after/detail/manifest.json'),('Agora — versão 97',OUT/'captures/after/detail/manifest.json')]:
    m=json.loads(manifest.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];items.append((label,Path(r['path']),(380,70,805,850)));manifests.append(m)
a,b=[m['record']['renders'][0] for m in manifests];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert manifests[0]['lighting']==manifests[1]['lighting']
rows=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop)
    factor=min(340/im.width,650/im.height);image=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
    x=15+375*i;draw.text((x,52),label,font=font,fill=(30,35,36));board.paste(image,(x+(345-image.width)//2,88+(650-image.height)//2));rows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[image.width,image.height]})
draw.text((18,746),'Contornos, fixações, botões chanfrados e desgaste local. Mesma câmera/luz no A/B.',font=small,fill=(48,52,54))
draw.text((18,770),'Textos ilegíveis não reproduzidos. Porta/topo preservados; acabamento ainda aproximado.',font=small,fill=(48,52,54))
p=OUT/'comparacao-detalhes97.jpg';assert not p.exists();board.save(p,quality=94,subsampling=0)
receipt={'path':str(p),'sha256':sha(p),'dimensions':board.size,'items':rows,'scope':'Reference photographed crop enlarged; actualGLB renders cropped/resized only. Baseline96capture reused after hash/camera/lightvalidation. No photo pixels in model/textures.'};f=OUT/'board97.json';assert not f.exists();f.write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf-8');print('DETAIL97_BOARD',p,sha(p))
