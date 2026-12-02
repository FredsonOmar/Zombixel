"""Visible delivery of both scoped corrections on the exact same model."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'
DEST=BASE/'boards'
if DEST.exists():raise FileExistsError(DEST)
items=[('Puxador fixado no metal',BASE/'renders/pull-on-metal-close.png'),('De dentro para fora: vidro transparente',BASE/'review/glass-inside.png')]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
scaled=[];records=[]
for label,path in items:
 with Image.open(path) as im:im.load();size=(round(im.width*480/im.height),480);scaled.append(im.convert('RGB').resize(size,Image.Resampling.LANCZOS))
 records.append({'label':label,'source':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
width=sum(i.width for i in scaled);image=Image.new('RGB',(width,560),(243,243,239));draw=ImageDraw.Draw(image);x=0
for (label,_),im in zip(items,scaled):
 draw.text((x+12,10),label,font=font,fill=(20,20,20));image.paste(im,(x,46));x+=im.width
draw.text((12,535),'Mesmo modelo: o corrimão externo aparece através do vidro. Sem interior ou objetos novos.',font=small,fill=(20,20,20))
DEST.mkdir();path=DEST/'puxador-e-vidro.jpg';image.save(path,quality=95)
with Image.open(path) as im:im.load()
receipt={'board':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'inputs':records,'model_sha256':hashlib.sha256((BASE/'candidate/soviet_grocery_store_v10.glb').read_bytes()).hexdigest()}
(DEST/'board-manifest.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False))
