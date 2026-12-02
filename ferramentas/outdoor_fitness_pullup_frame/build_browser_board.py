"""Build a contact sheet from hash-bound real browser captures."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/outdoor-fitness-pullup-frame'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    report=json.loads((OUT/'delivery.json').read_text(encoding='utf8'))
    assert report['sha256']==sha(ROOT/report['model'])
    records={row['view']:row for row in report['captures']}
    assert set(records)=={'front','reverse','top','hero'}
    canvas=Image.new('RGB',(1200,940),'#f2f2ef');draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    draw.text((12,8),'Barras fixas de praça — capturas reais do visualizador',font=font,fill='#25362e')
    for index,(view,label) in enumerate((('front','Frente'),('reverse','Verso'),('top','Topo'),('hero','Geral'))):
        row=records[view];path=ROOT/row['file'];assert sha(path)==row['sha256']
        with Image.open(path) as image:image.load();canvas.paste(image.convert('RGB').resize((600,410)),((index%2)*600,45+(index//2)*440))
        draw.text(((index%2)*600+12,457+(index//2)*440),label,font=font,fill='#25362e')
    canvas.save(OUT/'prancha-browser.jpg',quality=94)
    print(OUT/'prancha-browser.jpg')
