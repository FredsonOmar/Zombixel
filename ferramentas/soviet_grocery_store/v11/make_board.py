"""Show each new window class from outside and inside, without invented content."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass';DEST=BASE/'boards'
if DEST.exists():raise FileExistsError(DEST)
items=[('Vitrines frontais — fora','display-outside.png'),('Vitrines frontais — dentro','display-inside.png'),('Janela lateral — fora','side-outside.png'),('Janela lateral — dentro','side-inside.png')]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
width,height=600,450;pitch=486;image=Image.new('RGB',(1200,pitch*2+34),(245,245,240));draw=ImageDraw.Draw(image);inputs=[]
for i,(label,name) in enumerate(items):
 p=BASE/'review'/name
 with Image.open(p) as im:im.load();assert im.size==(1200,900);scaled=im.convert('RGB').resize((width,height),Image.Resampling.LANCZOS)
 x=(i%2)*width;y=(i//2)*pitch;draw.text((x+12,y+7),label,font=font,fill=(20,20,20));image.paste(scaled,(x,y+36));inputs.append({'label':label,'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
draw.text((12,pitch*2+8),'10 folhas de vidro: 6 da entrada + 3 vitrines + 1 lateral. Sem interior ou móveis novos.',font=small,fill=(20,20,20))
DEST.mkdir();out=DEST/'todos-vidros-transparentes.jpg';image.save(out,quality=95)
with Image.open(out) as im:im.load()
report={'board':out.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'inputs':inputs,'model_sha256':hashlib.sha256((BASE/'candidate/soviet_grocery_store_v11.glb').read_bytes()).hexdigest()}
(DEST/'board-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
