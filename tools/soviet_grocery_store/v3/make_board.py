"""Build hash-bound comparison boards from real source and actual GLB renders."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'
DEST=BASE/'boards'
if DEST.exists():raise FileExistsError(DEST)
DEST.mkdir()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',28)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
current=json.loads((BASE/'renders-final/render-manifest.json').read_text())
previous=json.loads((BASE/'v2-fixed-diagnostic/render-manifest.json').read_text())
ref=ROOT/'references/soviet-grocery-store/user-reference.png'
assert hashlib.sha256(ref.read_bytes()).hexdigest()=='a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416'
for manifest,folder in [(current,BASE/'renders-final'),(previous,BASE/'v2-fixed-diagnostic')]:
    for item in manifest['images']:
        assert hashlib.sha256((folder/item['image']).read_bytes()).hexdigest()==item['image_sha256']


def loaded(path,w):
    with Image.open(path) as image:
        image.load();image=image.convert('RGBA')
        return image.resize((w,round(image.height*w/image.width)),Image.Resampling.LANCZOS)


def row(board,im,title,x,y):
    draw=ImageDraw.Draw(board)
    box=draw.textbbox((0,0),title,font=font)
    pitch=box[3]-box[1]+24
    draw.text((x+15,y+10-box[1]),title,font=font,fill=(237,232,219))
    board.alpha_composite(im,(x,y+pitch))
    return y+pitch+im.height

w=1536
ref_im=loaded(ref,w)
hero=loaded(BASE/'renders-final/reference-low-view.png',w)
board=Image.new('RGBA',(w,ref_im.height+hero.height+160),(43,43,41,255))
y=row(board,ref_im,'REFERÊNCIA ENVIADA',0,0)
y=row(board,hero,'NOVO ESTUDO 3D — CORREÇÃO DE FACHADA E PROPORÇÕES',0,y+10)
ImageDraw.Draw(board).text((15,y+18),'Acabamento ainda aproximado. Versão anterior preservada; sem integração no jogo.',font=small,fill=(212,207,193))
board=board.crop((0,0,w,y+70)).convert('RGB')
p=DEST/'referencia-e-novo-estudo.jpg';board.save(p,quality=94)

old=loaded(BASE/'v2-fixed-diagnostic/fixed-high-diagnostic.png',768)
new=loaded(BASE/'renders-final/fixed-high-diagnostic.png',768)
assert current['images'][-1]['camera']==previous['images'][0]['camera']
assert current['images'][-1]['lens']==previous['images'][0]['lens']
ab=Image.new('RGBA',(1536,old.height+120),(43,43,41,255))
y=row(ab,old,'ANTES — V2 REJEITADA',0,0)
row(ab,new,'NOVO ESTUDO — V3',768,0)
ImageDraw.Draw(ab).text((15,y+16),'Diagnóstico com câmera e iluminação idênticas; não é o ângulo da referência.',font=small,fill=(212,207,193))
ab=ab.crop((0,0,1536,y+65)).convert('RGB')
ab.save(DEST/'antes-depois-mesma-camera.jpg',quality=94)
receipt={'model_sha256':current['sha256'],'reference_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'boards':[]}
for p in sorted(DEST.glob('*.jpg')):
    with Image.open(p) as image:image.load();size=image.size
    receipt['boards'].append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':size})
(DEST/'board-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt))
