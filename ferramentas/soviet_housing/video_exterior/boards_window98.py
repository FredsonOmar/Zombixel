"""98 reference/before/after board, actual reimported window captures."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-first98'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert sha(c['reference'])==c['reference_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
board=Image.new('RGB',(1200,760),(244,243,239));draw=ImageDraw.Draw(board);draw.text((18,12),'Primeira janela acima da entrada — vidros 98',font=font,fill=(25,28,29))
items=[('Vídeo — referência ampliada',Path(c['reference']),(225,408,309,545))];manifests=[];metrics={}
for case,label in (('before','Antes — versão 97'),('after','Agora — versão 98')):
    manifest=OUT/'captures'/case/'detail/manifest.json';m=json.loads(manifest.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];items.append((label,Path(r['path']),(395,80,905,785)));manifests.append(m)
    with Image.open(r['path']) as im:im.load();a=np.asarray(im.convert('RGB'),dtype=float)
    metrics[case]={'left_mean_rgb8':a[250:650,445:490].mean(axis=(0,1)).tolist(),'right_mean_rgb8':a[300:650,600:680].mean(axis=(0,1)).tolist()}
a,b=[m['record']['renders'][0] for m in manifests];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert manifests[0]['lighting']==manifests[1]['lighting']
rows=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop)
    factor=min(365/im.width,600/im.height);image=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
    x=15+400*i;draw.text((x,53),label,font=font,fill=(30,35,36));board.paste(image,(x+(370-image.width)//2,91+(600-image.height)//2));rows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[image.width,image.height]})
draw.text((18,706),'Somente material dos dois vidros. Vão, caixilhos, peitoril e demais prédio preservados.',font=small,fill=(48,52,54))
draw.text((18,734),'Mesma câmera/luz no A/B; perspectiva e luz diferentes do vídeo. Reflexos ainda simplificados.',font=small,fill=(48,52,54))
p=OUT/'comparacao-janela98.jpg';assert not p.exists();board.save(p,quality=94,subsampling=0)
receipt={'path':str(p),'sha256':sha(p),'dimensions':board.size,'items':rows,'metrics_display_patches':metrics,'measurement_scope':'RGB8displaymeans onfixedmanualpane patches, notradiance/albedo/physicalglass; noautomaticaestheticthreshold.','scope':'Reference lowresolutioncrop enlarged, actual97/98GLBrenders cropped/resized only. No photo pixels in model/textures.'};f=OUT/'board98.json';assert not f.exists();f.write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf-8');print('WINDOW98_BOARD',p,sha(p));print('PANE_RGB8_PATCHES',metrics)
