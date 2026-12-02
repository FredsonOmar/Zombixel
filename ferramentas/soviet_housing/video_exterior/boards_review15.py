"""Review13 vs review14 staging comparison, with verified images and cameras."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-15'
OLD=OUT/'baseline-review14/output/soviet-housing-video-exterior/review-14/final'
NEW=OUT/'final'
VARIANTS=('video_conservado','video_envelhecido')
VIEWS=('entrada','hero_vertical')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    previous=json.loads((OLD/'manifest.json').read_text())
    current=json.loads((NEW/'manifest.json').read_text())
    font=ImageFont.truetype('arial.ttf',22)
    receipts={}
    for variant in VARIANTS:
        before=next(r for r in previous['records'] if r['variant']==variant)
        after=next(r for r in current['records'] if r['variant']==variant)
        model=OUT/'candidate'/('bloco_baixo_'+variant+'.glb')
        if Path(after['model']).resolve()!=model.resolve() or sha(model)!=after['model_sha256']: raise RuntimeError('Candidate mismatch')
        for view in VIEWS:
            a=next(v for v in before['renders'] if v['view']==view)
            b=next(v for v in after['renders'] if v['view']==view)
            ap=OLD/(variant+'_'+view+'.png');bp=NEW/(variant+'_'+view+'.png')
            if sha(ap)!=a['sha256'] or sha(bp)!=b['sha256'] or Path(b['path']).resolve()!=bp.resolve(): raise RuntimeError('Image mismatch')
            if any(a[k]!=b[k] for k in ('camera_xyz','target_xyz','lens_mm')): raise RuntimeError('Camera mismatch')
            with Image.open(ap) as im: left=im.convert('RGB')
            with Image.open(bp) as im: right=im.convert('RGB')
            if left.size != right.size: raise RuntimeError('Size mismatch')
            w,h=left.size
            board=Image.new('RGB',(2*w+24,h+56),'#ece9e2'); draw=ImageDraw.Draw(board)
            draw.text((8,8),'Revisão 14 — '+variant+' / '+view,font=font,fill='#161616')
            draw.text((w+16,8),'Revisão 15 — mesma câmera / luz',font=font,fill='#161616')
            board.paste(left,(8,48));board.paste(right,(w+16,48))
            dest=OUT/('comparacao15-'+variant+'-'+view+'.jpg');board.save(dest,quality=95)
            receipts[dest.name]={'sha256':sha(dest),'before_sha256':a['sha256'],'after_sha256':b['sha256'],'model_sha256':after['model_sha256']}
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    latest=NEW/'video_envelhecido_hero_vertical.png'
    with Image.open(reference) as im:left=im.convert('RGB')
    with Image.open(latest) as im:right=im.convert('RGB')
    assert left.size==right.size==(576,1024)
    board=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(board)
    draw.text((8,8),'Referência — quadro 03',font=font,fill='#161616')
    draw.text((600,8),'Modelo — revisão 15',font=font,fill='#161616')
    board.paste(left,(8,48));board.paste(right,(592,48))
    dest=OUT/'referencia-modelo-final15.jpg';board.save(dest,quality=95)
    receipts[dest.name]={'sha256':sha(dest),'before_sha256':sha(reference),'after_sha256':sha(latest),'model_sha256':next(r['model_sha256'] for r in current['records'] if r['variant']=='video_envelhecido')}
    (OUT/'boards15.json').write_text(json.dumps(receipts,indent=2),encoding='utf-8')
    print(json.dumps(receipts,indent=2))
if __name__=='__main__': main()
