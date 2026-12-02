"""Actual same-camera/lights before-after; no retouching of render pixels."""
from pathlib import Path
import hashlib
import json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v4-localized-finish'
DEST=BASE/'boards'
if DEST.exists():raise FileExistsError(DEST)
DEST.mkdir()
BEFORE=BASE/'v3-before';AFTER=BASE/'renders-final'
a=json.loads((BEFORE/'render-manifest.json').read_text())
b=json.loads((AFTER/'render-manifest.json').read_text())
assert a['sha256']=='8290b52a9887afd829a2d6bce9b0d9447b5a5e3d685e0c38c94e62a55f4763e3'
assert b['sha256']=='f48b55b60dfa3d35284121b7afe946a0881e625dbec41cbb86ae37c7055fbc0d'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',27)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def opened(path):
    with Image.open(path) as image:image.load();return image.convert('RGBA')

def resized(path,width):
    im=opened(path);return im.resize((width,round(im.height*width/im.width)),Image.Resampling.LANCZOS)

def board(file,title,pairs,width=900):
    images=[];receipts=[]
    for key,left_title,right_title in pairs:
        av=next(x for x in a['images'] if x['image']==key)
        bv=next(x for x in b['images'] if x['image']==key)
        for k in ('camera','target','lens','shift','projected_model_aabb'):assert av[k]==bv[k]
        for root,view in [(BEFORE,av),(AFTER,bv)]:assert sha(root/key)==view['image_sha256']
        l,r=resized(BEFORE/key,width),resized(AFTER/key,width)
        images.append((l,r,left_title,right_title))
        receipts.append({'left':(BEFORE/key).relative_to(ROOT).as_posix(),'right':(AFTER/key).relative_to(ROOT).as_posix(),'camera_equal':True,'left_sha256':av['image_sha256'],'right_sha256':bv['image_sha256']})
    measure=ImageDraw.Draw(Image.new('RGB',(10,10)))
    line_h=measure.textbbox((0,0),'Árvore gyp',font=font)[3]+18
    h=55+sum(l.height+line_h+12 for l,_,_,_ in images)+65
    canvas=Image.new('RGBA',(width*2,h),(43,43,41,255));d=ImageDraw.Draw(canvas)
    d.text((18,12),title,font=font,fill=(238,232,216));y=55
    for l,r,lt,rt in images:
        d.text((18,y),lt,font=font,fill=(238,232,216));d.text((width+18,y),rt,font=font,fill=(238,232,216));y+=line_h
        canvas.alpha_composite(l,(0,y));canvas.alpha_composite(r,(width,y));y+=l.height+12
    d.text((18,y+7),'Mesma geometria, câmera e luz. Apenas mapas de reboco, tinta e concreto alterados.',font=small,fill=(210,204,192))
    dest=DEST/file;canvas.convert('RGB').save(dest,quality=95)
    return {'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest),'size':canvas.size,'pairs':receipts}

boards=[board('acabamento-antes-depois.jpg','MERCEARIA — REFINAMENTO DO ACABAMENTO',[('reference-low-view.png','ANTES — V3','AGORA — V4'),('wall-material-detail.png','DETALHE ANTERIOR','DETALHE NOVO')],width=1000)]
receipt={'baseline_sha256':a['sha256'],'candidate_sha256':b['sha256'],'renderer':'ferramentas/soviet_grocery_store/v4/render.py','boards':boards,'no_pixel_retouching':True,'same_camera_and_lighting':True}
(DEST/'board-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt))
