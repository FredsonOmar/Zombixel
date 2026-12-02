"""Hash-bound four-view delivery board from real reimport renders."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/timber-closed-window-insert'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    manifest=json.loads((OUT/'staging/render-manifest.json').read_text(encoding='utf8'))
    model=ROOT/'assets/environment_3d/timber_closed_window_insert/janela_madeira_fechada.glb'
    assert manifest['status']=='complete' and manifest['model_sha256']==sha(model)
    rows={row['view']:row for row in manifest['images']}
    assert set(rows)=={'hero','reverse','roof','detail'}
    canvas=Image.new('RGB',(1200,1375),'#f1f2f0')
    draw=ImageDraw.Draw(canvas)
    heading=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',28)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
    small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
    draw.text((16,10),'Janela de madeira fechada — proposta autoral',font=heading,fill='#26342e')
    draw.text((16,48),'10 malhas · 120 triângulos · 1,42 × 0,20 × 1,72 m · estética e integração pendentes',font=small,fill='#39443e')
    for index,(view,label) in enumerate((('hero','Vista principal'),('reverse','Vista reversa'),('roof','Vista elevada'),('detail','Emenda e travessas — detalhe'))):
        row=rows[view];path=ROOT/row['file']
        assert sha(path)==row['sha256']
        with Image.open(path) as image:
            image.load();tile=image.convert('RGB').resize((590,590),Image.Resampling.LANCZOS)
        x=5+(index%2)*600;y=90+(index//2)*640
        canvas.paste(tile,(x,y));draw.text((x+9,y+592),label,font=font,fill='#26342e')
    target=OUT/'prancha-entrega.jpg';canvas.save(target,quality=94)
    receipt={'file':target.relative_to(ROOT).as_posix(),'sha256':sha(target),'model_sha256':sha(model),'images':manifest['images'],'builder_sha256':sha(Path(__file__))}
    (OUT/'board-manifest.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('BOARD VERIFIED',target,receipt['sha256'])

if __name__=='__main__':main()
