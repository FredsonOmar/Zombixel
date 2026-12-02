"""Same-camera entrance comparison, with independently labelled source crop."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v7-door-metal'
out=BASE/'boards';out.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
pairs=[('Antes — v6',BASE/'before/entrance-metal-close.png'),('Depois — v7',BASE/'renders/entrance-metal-close.png')]
w,h=700,600
board=Image.new('RGB',(1400,680),(245,245,242));d=ImageDraw.Draw(board)
receipts=[]
for i,(label,p) in enumerate(pairs):
    with Image.open(p) as im:im.load();scaled=im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
    board.paste(scaled,(i*w,40));d.text((i*w+15,7),label,font=font,fill=(25,25,25))
    receipts.append({'label':label,'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
d.text((15,649),'Mesma câmera e luz. Somente pintura/aspereza do metal; geometria, vidro e avisos preservados.',font=small,fill=(25,25,25))
path=out/'entrada-antes-depois.jpg'
if path.exists():raise FileExistsError(path)
board.save(path,quality=94)
with Image.open(path) as im:im.load();assert im.size==(1400,680)
report={'board':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'inputs':receipts,'visual_acceptance':'pending'}
(out/'board-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
