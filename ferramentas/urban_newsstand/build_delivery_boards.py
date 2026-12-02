"""Build hash-bound delivery boards from the three recovered final render sets."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
SCOPE=json.loads((Path(__file__).parent/'continuous-batch.json').read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
bold=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',27)
labels={'hero':'Visão geral','reverse':'Lado oposto','roof':'Vista elevada','detail':'Inspeção complementar'}
records=[]
summary=Image.new('RGB',(1500,440),'#f4f4f1');sd=ImageDraw.Draw(summary)
sd.text((14,7),'Lote urbano/industrial · três modelos autorais',font=bold,fill='#24332b')
for index,item in enumerate(SCOPE['items']):
    out=ROOT/'output'/item['output'];stage=out/'staging'
    render=json.loads((stage/'render-manifest.json').read_text())
    model=stage/('build2.glb' if item['id']=='urban_newsstand' else 'final-b.glb')
    assert render['model_sha256']==sha(model)
    assert render['script_sha256']==sha(ROOT/'ferramentas'/item['id']/'render.py')
    rows={row['view']:row for row in render['images']}
    assert set(rows)==set(labels)
    board=Image.new('RGB',(1400,1080),'#f4f4f1');draw=ImageDraw.Draw(board)
    draw.text((16,8),item['label']+' · avaliação visual pendente',font=bold,fill='#24332b')
    for i,key in enumerate(labels):
        path=ROOT/rows[key]['file'];assert sha(path)==rows[key]['sha256']
        with Image.open(path) as im:
            im.load();tile=im.convert('RGB').resize((700,455),Image.Resampling.LANCZOS)
            if key=='hero':summary.paste(im.convert('RGB').resize((500,325),Image.Resampling.LANCZOS),(index*500,50))
        x,y=(i%2)*700,60+(i//2)*500
        board.paste(tile,(x,y));draw.text((x+14,y+462),labels[key],font=font,fill='#24332b')
    target=out/'prancha-entrega.jpg';board.save(target,quality=94)
    with Image.open(target) as im:im.load()
    rec={'asset_id':item['id'],'model_sha256':sha(model),'board':target.relative_to(ROOT).as_posix(),'board_sha256':sha(target),'views':list(labels)}
    (out/'board-manifest.json').write_text(json.dumps(rec,indent=2),encoding='utf8');records.append(rec)
    sd.text((index*500+12,380),item['label'],font=font,fill='#24332b')
sd.text((14,411),'Enquadramento individual por modelo; não é comparação em escala.',font=font,fill='#45554d')
target=ROOT/'output/urban-newsstand/lote-urbano-industrial.jpg';summary.save(target,quality=95)
(ROOT/'output/urban-newsstand/batch-board-manifest.json').write_text(json.dumps({'file':target.relative_to(ROOT).as_posix(),'sha256':sha(target),'items':records},indent=2),encoding='utf8')
print(target)
