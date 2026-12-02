"""Focused before/after uses the same camera and neutral inspection light."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v12-white-interior';OUT=BASE/'boards'
if OUT.exists():raise FileExistsError(OUT)
OUT.mkdir()
font='C:/Windows/Fonts/segoeui.ttf';title=ImageFont.truetype(font,30);label=ImageFont.truetype(font,24);small=ImageFont.truetype(font,18)
width=780;pad=20;header=100;caption=44;crop=(0,0,1200,830);sources=[(BASE/'before-neutral/display-inside.png','Antes — v11'),(BASE/'review-a/display-inside.png','Depois — mesma textura branca')]
photos=[];records=[]
for path,text in sources:
 with Image.open(path) as im:im.load();pic=im.convert('RGB').crop(crop);pic.thumbnail((width,10000),Image.Resampling.LANCZOS)
 photos.append((pic,text));records.append({'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'label':text,'crop':crop})
height=max(p.height for p,_ in photos);footer=60
board=Image.new('RGB',(2*width+3*pad,header+caption+height+footer),(246,245,242));d=ImageDraw.Draw(board)
d.text((pad,14),'Mercearia — acabamento interno branco',font=title,fill=(31,35,38));d.text((pad,60),'Mesma câmera e iluminação neutra de inspeção nos dois modelos.',font=small,fill=(78,83,88))
for i,(photo,text) in enumerate(photos):
 x=pad+i*(width+pad);d.text((x,header),text,font=label,fill=(31,35,38));board.paste(photo,(x,header+caption))
d.text((pad,header+caption+height+14),'Paredes, teto e piso na textura branca existente. Vidros e ferragens preservados.',font=small,fill=(78,83,88))
path=OUT/'interior-branco-antes-depois.jpg';board.save(path,quality=95,subsampling=0)
with Image.open(path) as im:im.load()
meta={'board':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'sources':records,'before_model_sha256':'742056b3331adf0e1c73988acd445c35b82901462b5d1210907f6e151bb20ae1','model_sha256':hashlib.sha256((BASE/'candidate-a/soviet_grocery_store_v12.glb').read_bytes()).hexdigest(),'inspection_light':'Same gray hemisphere ground bounce for both inside views; original exterior light unchanged; no lights authored in the GLB.'}
(OUT/'board-manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
