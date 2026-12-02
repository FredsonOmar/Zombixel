"""Hash-bound reference/old/corrected boards. No publication of staging models."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65'
REF=ROOT/'docs/main/references/soviet-buildings/user-canopy-correction65'
FONT=ImageFont.truetype('arial.ttf',21)
SMALL=ImageFont.truetype('arial.ttf',18)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(case,variant):
    manifest=json.loads((OUT/'captures'/case/variant/'manifest.json').read_text())
    row=manifest['record']
    assert sha(row['model'])==row['model_sha256']
    for view in row['renders']:
        assert sha(view['path'])==view['sha256']
        with Image.open(view['path']) as image:image.load()
    return manifest


def main():
    target=OUT/'presentation'
    assert not target.exists()
    old=load('baseline','video_envelhecido')
    new=load('candidate','video_envelhecido')
    clean=load('candidate','video_conservado')
    oldviews={r['view']:r for r in old['record']['renders']}
    newviews={r['view']:r for r in new['record']['renders']}
    for view in newviews:
        for field in ('camera_xyz','target_xyz'):
            assert oldviews[view][field]==newviews[view][field]
    recipe={}
    for path in sorted((ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')):
        recipe[path.relative_to(ROOT).as_posix()]=sha(path)
    pair=[]
    for condition in ('conservado','envelhecido'):
        name='bloco_baixo_video_'+condition+'.glb'
        a,b=OUT/'candidate'/name,OUT/'rebuild-check'/name
        assert sha(a)==sha(b)
        pair.append({'candidate':str(a),'rebuilt':str(b),'sha256':sha(a)})
    target.mkdir()
    boards={}
    for view,reference,refbox,renderbox in (
        ('front','user-front.png',(220,215,1250,455),(115,240,1090,360)),
        ('top','user-top.png',(210,180,1340,625),(65,240,1135,610)),
    ):
        # Independent crops emphasize the same detail, not registered cameras
        # or a claim that scaling images establishes dimensions.
        entries=[(REF/reference,refbox,'Referência enviada por você'),
                 (Path(oldviews[view]['path']),renderbox,'Antes — revisão 64'),
                 (Path(newviews[view]['path']),renderbox,'Correção em teste — revisão 65')]
        width,height=740,410 if view=='top' else 230
        board=Image.new('RGB',(width*3+48,height+155),'#eae7e0')
        draw=ImageDraw.Draw(board)
        for j,(path,box,label) in enumerate(entries):
            x=12+j*(width+12)
            draw.text((x,10),label,font=FONT,fill='#191919')
            with Image.open(path) as image:
                crop=image.convert('RGB').crop(box)
                crop.thumbnail((width,height),Image.Resampling.LANCZOS)
                board.paste(crop,(x,48+(height-crop.height)//2))
        lines=['Centro mais largo + duas abas triangulares recuadas; retirada a barra baixa isolada.',
               'Recortes ampliados separadamente; câmeras e proporções ainda aproximadas. Acabamento/lâmpada não corrigidos.',
               'Somente candidato de teste. Os modelos principais continuam na revisão 64; aparência aguardando avaliação.']
        for i,line in enumerate(lines):draw.text((12,height+64+i*26),line,font=SMALL,fill='#222222')
        path=target/('comparacao-'+view+'65.jpg')
        board.save(path,quality=95)
        boards[view]={'path':str(path),'sha256':sha(path),'inputs':[{'path':str(p),'sha256':sha(p),'crop':list(box)} for p,box,label in entries]}
    receipt={'status':'staging_only_appearance_pending','models':pair,'fresh_rebuild_identical':True,
             'tests':{'log':str(OUT/'test-final65.log'),'sha256':sha(OUT/'test-final65.log'),'executed':6},
             'captures':[old,new,clean],'boards':boards,'source_hashes':recipe,
             'limits':['Only shape and left support top fit changed; no lamp or new wear.','Inspection cameras, not calibrated reference match. Same height planes retained as artistic approximation.','Canonical64 unchanged; no Godot/gameplay/catalog acceptance; STOP maintained.']}
    (OUT/'delivery-staging65.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('BOARDS65_OK',len(boards),'rebuild_pair',len(pair),'captures',sum(len(m['record']['renders']) for m in (old,new,clean)))


if __name__=='__main__':main()
