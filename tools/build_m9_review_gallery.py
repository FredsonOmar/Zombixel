"""Package real unpixelized capture angles for a small script-free chat review."""
import base64
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/m9-reference'
PAGE=ROOT/'docs/main/previews/m9-shape-review.html'


def build():
    cards=[]
    sheet=Image.new('RGB',(1200,640),'white')
    draw=ImageDraw.Draw(sheet)
    records=[]
    for i,(view,label) in enumerate((('side','Vista lateral'),('hero','Vista 3/4'))):
        path=OUT/f'model-{view}.png'
        payload=path.read_bytes()
        with Image.open(path) as raw:
            image=raw.convert('RGB')
            assert image.width>400 and image.height>400
            image.thumbnail((600,600))
            sheet.paste(image,(i*600,36))
        draw.text((i*600+18,12),label,fill='#30363d',font_size=18)
        uri='data:image/png;base64,'+base64.b64encode(payload).decode()
        cards.append(f'<figure><div class="tile"><img src="{uri}" alt="Render real do modelo 3D: {label}" width="600" height="600"></div><figcaption>{label}</figcaption></figure>')
        records.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(payload).hexdigest()})
    sheet.save(OUT/'shape-review.png',optimize=True)
    page='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Pistola — avaliação do modelo</title><style>
    *{box-sizing:border-box}.review{width:620px;max-width:100%;color:var(--foreground,#29303b);font-family:inherit;padding:4px 0 8px}h1{font-size:18px;line-height:1.3;margin:0 0 8px}p{font-size:12px;line-height:1.4;color:var(--muted-foreground,#66707d);margin:7px 0}.angles{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0;width:calc(50% - 6px)}.tile{aspect-ratio:1;border:2px solid #17191b;background:white;overflow:hidden}img{display:block;width:100%;height:100%;object-fit:contain}figcaption{font-size:13px;margin-top:5px}
    </style></head><body><div class="review"><h1>Pistola — modelo 3D pela referência</h1><div class="angles">'''+''.join(cards)+'''</div><p>Capturas reais do modelo · sem pixelização · aparência ainda em avaliação · não integrado ao jogo.</p></div></body></html>'''
    data=page.encode('utf-8')
    assert len(data)<512*1024
    PAGE.write_bytes(data)
    report={'model_sha256':hashlib.sha256((ROOT/'assets/weapons/m9_reference.glb').read_bytes()).hexdigest(),
            'views':records,'preview_bytes':len(data),'pixelized':False,'status':'awaiting_visual_approval'}
    (OUT/'shape-review.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':
    build()
