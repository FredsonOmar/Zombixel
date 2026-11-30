"""Reference/baseline/candidate comparison; source photos stay out of textures."""
from pathlib import Path
import hashlib,json,os
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v8-entrance'
DEST=Path(os.environ.get('GROCERY_V8_BOARDS',str(BASE/'boards-final-c'))).resolve()
DEST.relative_to(BASE.resolve())
if DEST.exists():raise FileExistsError('Fresh board destination required')
current=Path(os.environ.get('GROCERY_V8_CLOSE',str(BASE/'renders-final-c/entrance-construction-close.png')))
reference=ROOT/'references/soviet-grocery-store/user-reference.png'
baseline=ROOT/'output/soviet-grocery-store/v7-door-metal/renders/entrance-metal-close.png'
items=[('Referência original',reference,(655,260,918,695)),('Antes — v7',baseline,(330,145,1050,1070)),('Entrada corrigida — v8',current,(330,145,1050,1070))]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
width,height=400,630
board=Image.new('RGB',(1200,740),(240,240,236));d=ImageDraw.Draw(board)
records=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as image:image.load();im=image.convert('RGB').crop(crop)
    scale=min((width-24)/im.width,height/im.height);size=(round(im.width*scale),round(im.height*scale));im=im.resize(size,Image.Resampling.LANCZOS)
    d.rectangle((i*width,45,(i+1)*width-1,45+height),fill=(45,45,43))
    board.paste(im,(i*width+(width-im.width)//2,45+(height-im.height)//2));d.text((i*width+12,9),label,font=font,fill=(20,20,20))
    records.append({'label':label,'image':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'crop':crop})
d.text((12,687),'V7/V8: mesma câmera e luz. Foto: perspectiva distinta; dimensões aproximadas.',font=small,fill=(20,20,20))
d.text((12,713),'Avisos não reproduzem textos/logos; vidro é uma aproximação visual, sem interior modelado.',font=small,fill=(20,20,20))
DEST.mkdir(parents=True);out=DEST/'entrada-referencia-antes-depois.jpg';board.save(out,quality=95)
with Image.open(out) as image:image.load();assert image.size==(1200,740)
report={'board':out.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'inputs':records,'human_visual_acceptance':'pending'}
(DEST/'board-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
