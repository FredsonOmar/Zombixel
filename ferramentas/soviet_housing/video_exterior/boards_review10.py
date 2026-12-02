"""Create review10 staging boards only, after all ten captures are present."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-10'
OLD = OUT / 'baseline-review09/output/soviet-housing-video-exterior/review-09/final'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
data = json.loads((OUT/'final/manifest.json').read_text())
prior = json.loads((OLD/'manifest.json').read_text())
variants = ('video_conservado', 'video_envelhecido')
views = ('full', 'roof', 'entrada', 'sacadas', 'hero_vertical')
assert {r['variant'] for r in data['records']} == set(variants)
for row in data['records']:
    assert Path(row['model']).resolve().parent == (OUT/'candidate').resolve()
    assert sha(row['model']) == row['model_sha256']
    assert len(row['renders']) == 5 and {v['view'] for v in row['renders']} == set(views)
    before = next(r for r in prior['records'] if r['variant'] == row['variant'])
    for v in row['renders']:
        assert sha(v['path']) == v['sha256']
        with Image.open(v['path']) as image: image.load()
        prev = next(x for x in before['renders'] if x['view'] == v['view'])
        assert all(v[k] == prev[k] for k in ('camera_xyz','target_xyz','lens_mm'))
        assert sha(OLD/Path(prev['path']).name) == prev['sha256']
font = ImageFont.truetype('arial.ttf',24)
aged = next(r for r in data['records'] if r['variant']=='video_envelhecido')
hero = Path(next(v['path'] for v in aged['renders'] if v['view']=='hero_vertical'))
oldhero = OLD/'video_envelhecido_hero_vertical.png'
ref = ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
def pair(left,right,labels,name):
    a=Image.open(left).convert('RGB'); b=Image.open(right).convert('RGB')
    assert a.size == b.size == (576,1024)
    im=Image.new('RGB',(1176,1084),'#ece9e2'); draw=ImageDraw.Draw(im)
    for x,label in zip((8,600),labels): draw.text((x,8),label,font=font,fill='#161616')
    im.paste(a,(8,48)); im.paste(b,(592,48)); im.save(OUT/name,quality=95)
pair(oldhero,hero,('Revisão 09','Revisão 10 — mesma câmera/luz'),'antes09-depois10.jpg')
pair(ref,hero,('Referência — quadro 03','Modelo — revisão 10'),'referencia-modelo-final10.jpg')
a=Image.open(oldhero).convert('RGB').crop((130,150,410,665)).resize((324,596))
b=Image.open(hero).convert('RGB').crop((130,150,410,665)).resize((324,596))
im=Image.new('RGB',(672,652),'#ece9e2'); draw=ImageDraw.Draw(im)
draw.text((8,8),'09 — janelas',font=font,fill='#161616'); draw.text((344,8),'10 — janelas',font=font,fill='#161616')
im.paste(a,(8,48)); im.paste(b,(340,48)); im.save(OUT/'detalhe-janelas10.jpg',quality=95)
sheet=Image.new('RGB',(1800,1000),'#ece9e2'); draw=ImageDraw.Draw(sheet)
for row,key in enumerate(variants):
    rec=next(r for r in data['records'] if r['variant']==key)
    for col,view in enumerate(views):
        im=Image.open(next(v['path'] for v in rec['renders'] if v['view']==view)).convert('RGB'); im.thumbnail((350,440))
        sheet.paste(im,(col*360+(360-im.width)//2,row*500+48+(440-im.height)//2))
        draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
sheet.save(OUT/'dez-vistas-final10.jpg',quality=95)
for name in ('antes09-depois10.jpg','referencia-modelo-final10.jpg','detalhe-janelas10.jpg','dez-vistas-final10.jpg'):
    with Image.open(OUT/name) as image: image.load()
    print(name,sha(OUT/name))
