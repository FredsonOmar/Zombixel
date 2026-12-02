"""Labeled boards from verified real render bytes; never generate substitute art."""
from pathlib import Path
import hashlib
import json
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/structure-completion-batch'
FONT=Path('C:/Windows/Fonts/segoeui.ttf')
BOLD=Path('C:/Windows/Fonts/segoeuib.ttf')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    inventory_path=OUT/'verified-inventory.json'
    inventory=json.loads(inventory_path.read_text(encoding='utf-8'))
    if inventory['errors'] or inventory['status']!='verified_resource_inventory':
        raise ValueError('Boards require a complete verified inventory')
    rows=inventory['artifacts']
    if len(rows)!=inventory['expected_state_files']:
        raise ValueError('Board inventory count mismatch')
    folder=OUT/'boards'
    folder.mkdir(parents=True,exist_ok=True)
    titles={'architecture':'Arquitetura hospitalar','support':'Apoio hospitalar','shelter':'Abrigo e cercamento'}
    records=[]
    for group in ['architecture','support','shelter']:
        group_rows=[r for r in rows if r['group']==group]
        for start in range(0,len(group_rows),9):
            page_rows=group_rows[start:start+9]
            columns=min(3,len(page_rows))
            card_w,card_h=440,365
            width=columns*card_w
            height=120+((len(page_rows)+columns-1)//columns)*card_h
            board=Image.new('RGB',(width,height),'#f2f3ef')
            draw=ImageDraw.Draw(board)
            draw.text((18,12),titles[group]+' | '+str(start//9+1),font=ImageFont.truetype(str(BOLD),28),fill='#1e3028')
            draw.text((18,55),'Renders dos GLBs reais · estados estáticos · aparência ainda não aprovada',font=ImageFont.truetype(str(FONT),18),fill='#4b554f')
            page_record={'group':group,'page':start//9+1,'items':[]}
            for index,row in enumerate(page_rows):
                model=ROOT/row['path']
                if sha(model)!=row['sha256']:
                    raise ValueError('Model changed before board: '+row['slug'])
                source=row['renders'][0]
                path=ROOT/source['path']
                if sha(path)!=source['sha256']:
                    raise ValueError('Render changed before board: '+source['path'])
                with Image.open(path) as image:
                    image.load()
                    tile=ImageOps.contain(image.convert('RGB'),(card_w-24,270),Image.Resampling.LANCZOS)
                x=(index%columns)*card_w
                y=120+(index//columns)*card_h
                draw.rounded_rectangle((x+8,y+5,x+card_w-8,y+card_h-8),radius=9,fill='white',outline='#cbd2cb')
                board.paste(tile,(x+(card_w-tile.width)//2,y+12+(270-tile.height)//2))
                number=rows.index(row)+1
                label=str(number).zfill(2)+' · '+row['label']
                for line_no,line in enumerate(textwrap.wrap(label,width=43)[:3]):
                    draw.text((x+18,y+288+line_no*21),line,font=ImageFont.truetype(str(FONT),17),fill='#22352b')
                page_record['items'].append({'number':number,'slug':row['slug'],'model_sha256':row['sha256'],'source_render':source['path'],'source_sha256':source['sha256']})
            output=folder/(group+'-'+str(start//9+1)+'.jpg')
            board.save(output,quality=94,subsampling=0)
            with Image.open(output) as check:
                check.load()
                assert check.size==(width,height)
            page_record.update({'path':output.relative_to(ROOT).as_posix(),'sha256':sha(output),'dimensions':[width,height]})
            records.append(page_record)
    report={'inventory_sha256':sha(inventory_path),'boards':records,'item_count':sum(len(r['items']) for r in records),'visual_inspection':'pending_parent_pixel_review'}
    if report['item_count']!=len(rows):
        raise ValueError('Board rows lost or duplicated')
    (folder/'boards.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'boards':len(records),'items':report['item_count'],'paths':[r['path'] for r in records]},ensure_ascii=False,indent=2))


if __name__=='__main__':
    build()
