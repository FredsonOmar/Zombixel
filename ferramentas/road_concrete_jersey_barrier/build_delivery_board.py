"""Build delivery boards only from complete hash-bound jersey-barrier evidence."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/road-concrete-jersey-barrier'
VIEWS=('hero','reverse','roof','detail')
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def validate_views(records):
    if len(records)!=len(VIEWS) or {r['view'] for r in records}!=set(VIEWS):
        raise ValueError('Require exactly one hero, reverse, roof and detail')
    return {row['view']:row for row in records}


def build():
    stage=OUT/'staging';model=stage/'final-b.glb'
    manifest=json.loads((stage/'render-manifest.json').read_text(encoding='utf8'))
    if manifest.get('status')!='complete':raise ValueError('Render set incomplete')
    h=sha(model)
    if manifest['model_sha256']!=h or manifest['script_sha256']!=sha(ROOT/'ferramentas/road_concrete_jersey_barrier/render.py'):
        raise ValueError('Model/render recipe changed; preserve old evidence and rerender')
    views=validate_views(manifest['images'])
    board=Image.new('RGB',(1400,1040),'#f2f2ef');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    draw.text((14,8),'Barreira modular de concreto — avaliação estética pendente',font=font,fill='#25362e')
    labels=('Visão geral','Verso','Vista elevada','Perfil / recesso — detalhe')
    image_records=[]
    for i,(view,label) in enumerate(zip(VIEWS,labels)):
        row=views[view];path=(ROOT/row['file']).resolve()
        if not path.is_relative_to((OUT/'renders').resolve()):raise ValueError('Unexpected render path')
        if sha(path)!=row['sha256']:raise ValueError('Render image hash mismatch: '+view)
        with Image.open(path) as raster:
            raster.load();tile=ImageOps.pad(raster.convert('RGB'),(700,455),color='#f2f2ef');board.paste(tile,((i%2)*700,46+(i//2)*490))
        draw.text(((i%2)*700+12,502+(i//2)*490),label,font=font,fill='#25362e')
        image_records.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path)})
    target=OUT/'prancha-entrega.jpg';board.save(target,quality=94)
    with Image.open(target) as image:image.load()
    result={'asset_id':'road_concrete_jersey_barrier','model_sha256':h,'file':target.relative_to(ROOT).as_posix(),'sha256':sha(target),'images':image_records,'human_approval':'pending'}
    (OUT/'board-manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(target)


if __name__=='__main__':build()
