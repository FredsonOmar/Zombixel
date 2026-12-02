"""Create an immutable labeled visual round from actual model/render records."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/soviet-housing-variations'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--round');parser.add_argument('--batch',choices=('roof','volume'),default='roof');args=parser.parse_args()
    args.round=args.round or ('roof-variations-01' if args.batch=='roof' else 'volume-variations-01')
    output=OUT if args.batch=='roof' else ROOT/'output/soviet-housing-volumes'
    if not args.round.replace('-','').isalnum():raise ValueError('Invalid round identifier')
    record_path=output/(args.round+'.json')
    if record_path.exists():raise FileExistsError('Round already recorded; choose a new --round identifier')
    manifest=json.loads((output/'variations-manifest.json').read_text(encoding='utf-8'))
    rows=[]
    labels={'duas_aguas':'Duas águas','quatro_aguas':'Quatro águas'}
    conditions={'conservado':'conservado','envelhecido':'envelhecido'}
    board=Image.new('RGB',(1760,1220),'#e8e6e0');draw=ImageDraw.Draw(board)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
    title='Variações de cobertura — bloco baixo' if args.batch=='roof' else 'Bloco baixo — compacto e alongado'
    subtitle='Mesma fachada e sacadas · duas formas de telhado · conservado e envelhecido' if args.batch=='roof' else 'Módulos sem esticar · cinco andares · mesma escala de comparação'
    draw.text((24,18),title,font=font(38),fill='#242822')
    draw.text((24,64),subtitle,font=font(23),fill='#53594f')
    details=Image.new('RGB',(1760,1080),'#e8e6e0');dd=ImageDraw.Draw(details)
    for i,entry in enumerate(manifest['items']):
        model=Path(entry['model'])
        if sha(model)!=entry['sha256']:raise ValueError('Stale model manifest')
        record=json.loads((output/('render-'+entry['id']+'.json')).read_text(encoding='utf-8'))
        if record['model_sha256']!=entry['sha256']:raise ValueError('Render/model mismatch')
        lookup={r['view']:r for r in record['renders']}
        for row in record['renders']:
            if sha(Path(row['path']))!=row['sha256']:raise ValueError('Render file changed')
        hero_key='cobertura' if args.batch=='roof' else 'frente'
        detail_key='cobertura_detalhe' if args.batch=='roof' else 'cobertura'
        hero=Image.open(lookup[hero_key]['path']);hero.load()
        detail=Image.open(lookup[detail_key]['path']);detail.load()
        x=20+(i%2)*870;y=96+(i//2)*550
        draw.rounded_rectangle((x,y,x+850,y+530),radius=10,fill='white')
        board.paste(ImageOps.contain(hero.convert('RGB'),(826,424),Image.Resampling.LANCZOS),(x+12,y+12))
        name=(labels[entry['roof_style']] if args.batch=='roof' else entry['design_label'])+' · '+conditions[entry['condition']]
        draw.text((x+18,y+452),str(i+1)+' — '+name,font=font(29),fill='#242822')
        draw.text((x+18,y+495),'Geometria 3D autoral · estudo de exterior',font=font(21),fill='#53594f')
        dy=12+(i//2)*530
        details.paste(ImageOps.contain(detail.convert('RGB'),(850,436),Image.Resampling.LANCZOS),(x,dy+43))
        dd.text((x+12,dy+5),str(i+1)+' — '+name,font=font(27),fill='#242822')
        rows.append({'number':i+1,'id':entry['id'],'name':name,'model':str(model),'model_sha256':entry['sha256'],'image':lookup[hero_key],'detail':lookup[detail_key],'aesthetic_approved':False,'gameplay_integrated':False})
    if len(rows)!=len({r['id'] for r in rows}) or len(rows)!=4:raise ValueError('Unexpected batch size')
    draw.text((24,1194),'Renders reais dos GLBs reimportados no Mixar · referência de forma, não reconstrução exata · fora da cena do jogo',font=font(16),fill='#53594f')
    board_path=output/(args.round+'.jpg');board.save(board_path,quality=95)
    details_path=output/(args.round+'-details.jpg');details.save(details_path,quality=95)
    for path in (board_path,details_path):
        image=Image.open(path);image.load()
    record={'round':args.round,'category':'Variações de telhado do mesmo bloco residencial baixo' if args.batch=='roof' else 'Comprimentos compacto e alongado do bloco baixo','items':rows,'board':str(board_path),'board_sha256':sha(board_path),'details_board':str(details_path),'details_sha256':sha(details_path),'source_hashes':{p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}}
    record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'round':args.round,'models':len(rows),'board':str(board_path),'details':str(details_path)},indent=2,ensure_ascii=False))


if __name__=='__main__':main()
