"""Build review11 controlled comparison boards from hash-verified rendered models."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-11'
OLD=OUT/'baseline-review10/output/soviet-housing-video-exterior/review-10/final'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
NAMES=('antes10-depois11.jpg','referencia-modelo-final11.jpg','detalhe-juntas11.jpg','dez-vistas-final11.jpg')

def main():
    data=json.loads((OUT/'final/manifest.json').read_text())
    old=json.loads((OLD/'manifest.json').read_text())
    for row in data['records']:
        assert sha(row['model'])==row['model_sha256']
        before=next(r for r in old['records'] if r['variant']==row['variant'])
        assert len(row['renders'])==5
        for v in row['renders']:
            assert sha(v['path'])==v['sha256']
            with Image.open(v['path']) as im:im.load()
            prev=next(x for x in before['renders'] if x['view']==v['view'])
            assert all(v[k]==prev[k] for k in ('camera_xyz','target_xyz','lens_mm'))
    font=ImageFont.truetype('arial.ttf',24)
    after=OUT/'final/video_envelhecido_hero_vertical.png'
    prior=OLD/'video_envelhecido_hero_vertical.png'
    ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    def pair(left,right,labels,name):
        a=Image.open(left).convert('RGB');b=Image.open(right).convert('RGB');assert a.size==b.size==(576,1024)
        im=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(im)
        for x,label in zip((8,600),labels):draw.text((x,8),label,font=font,fill='#161616')
        im.paste(a,(8,48));im.paste(b,(592,48));im.save(OUT/name,quality=95)
    pair(prior,after,('Revisão 10','Revisão 11 — mesma câmera/luz'),NAMES[0])
    pair(ref,after,('Referência — quadro 03','Modelo — revisão 11'),NAMES[1])
    im=Image.new('RGB',(1128,652),'#ece9e2');draw=ImageDraw.Draw(im)
    for image,x,label in ((prior,8,'10 — juntas finas'),(after,572,'11 — selante irregular')):
        crop=Image.open(image).convert('RGB').crop((120,270,400,568)).resize((548,584),Image.Resampling.LANCZOS)
        draw.text((x,8),label,font=font,fill='#161616');im.paste(crop,(x,48))
    im.save(OUT/NAMES[2],quality=95)
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for y,variant in enumerate(('video_conservado','video_envelhecido')):
        row=next(r for r in data['records'] if r['variant']==variant)
        for x,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            image=Image.open(next(v['path'] for v in row['renders'] if v['view']==view)).convert('RGB');image.thumbnail((350,440))
            sheet.paste(image,(x*360+(360-image.width)//2,y*500+48+(440-image.height)//2))
            draw.text((x*360+8,y*500+8),variant[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/NAMES[3],quality=95)
    receipt={name:sha(OUT/name) for name in NAMES}
    (OUT/'boards11.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
