"""Freeze the corrected review04 checkpoint without altering partial evidence."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,datetime,re
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-04'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def publish():
    dest=OUT/'final-review-04b.json'
    if dest.exists():raise RuntimeError('Immutable checkpoint already exists')
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    manifest=json.loads((OUT/'final-parent/manifest.json').read_text())
    assert len(manifest['records'])==2
    protected=json.loads((OUT.parent/'protected-before.json').read_text())
    assert len(protected)==14
    for p,h in protected.items():assert sha(p)==h,p
    for rec in manifest['records']:
        assert sha(rec['model'])==rec['model_sha256']
        assert {v['view'] for v in rec['renders']}=={'full','roof','entrada','sacadas','hero_vertical'}
        for v in rec['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
    snapshot=json.loads((OUT/'baseline-review03/snapshot.json').read_text())
    for item in snapshot.values():assert sha(item['snapshot'])==item['sha256']
    testlog=(OUT/'test-parent-final.log').read_text()
    assert re.search(r'Ran 13 tests',testlog) and testlog.rstrip().endswith('OK')
    determinant=json.loads((OUT/'determinism-parent-final.json').read_text())
    assert determinant['identical'] and determinant['fresh_process'] and determinant['exit_code']==0
    for p,h in determinant['after'].items():assert sha(p)==h
    font=ImageFont.truetype('arial.ttf',24)
    aged=next(r for r in manifest['records'] if r['variant']=='video_envelhecido')
    new=next(v['path'] for v in aged['renders'] if v['view']=='hero_vertical')
    ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    old=OUT/'baseline-review03/output/soviet-housing-video-exterior/review-03/final/video_envelhecido_hero_vertical.png'
    partial=OUT/'partial-regular-frames/output/soviet-housing-video-exterior/review-04/final/video_envelhecido_hero_vertical.png'
    def board(left,right,labels,name):
        a=Image.open(left).convert('RGB');b=Image.open(right).convert('RGB');assert a.size==b.size==(576,1024)
        result=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(result)
        for label,x in zip(labels,(8,600)):draw.text((x,8),label,font=font,fill='#161616')
        result.paste(a,(8,48));result.paste(b,(592,48));result.save(OUT/name,quality=95)
    board(ref,new,('Referência — quadro 03','Modelo — revisão 04 corrigida'),'referencia-modelo-final04b.jpg')
    board(old,new,('Revisão 03','Revisão 04 corrigida — mesma luz'),'antes03-depois04b.jpg')
    board(partial,new,('Estudo 04 — molduras inadequadas','04 corrigida — reparos na parede'),'correcao-molduras-04b.jpg')
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for row,key in enumerate(('video_conservado','video_envelhecido')):
        rec=next(r for r in manifest['records'] if r['variant']==key)
        for col,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            path=next(v['path'] for v in rec['renders'] if v['view']==view)
            im=Image.open(path).convert('RGB');im.thumbnail((350,440))
            x=col*360+(360-im.width)//2;y=row*500+48+(440-im.height)//2
            sheet.paste(im,(x,y));draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/'dez-vistas-final04b.jpg',quality=95)
    names=('referencia-modelo-final04b.jpg','antes03-depois04b.jpg','correcao-molduras-04b.jpg','dez-vistas-final04b.jpg')
    audit=json.loads((OUT/'audit-parent-final.json').read_text())
    report={'created':datetime.datetime.now().isoformat(),'status':'verified checkpoint; fidelity goal not complete; aesthetic approval pending','records':manifest['records'],'resource_audit':audit,'tests_passed':13,'renders':sum(len(r['renders']) for r in manifest['records']),'protected_models':protected,'baseline03_files_verified':len(snapshot),'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')},'reference':{'path':str(ref),'sha256':sha(ref),'rights':'unknown; study reference only; not embedded in model'},'boards':{n:sha(OUT/n) for n in names},'manifest_sha256':sha(OUT/'final-parent/manifest.json'),'tests_sha256':sha(OUT/'test-parent-final.log'),'determinism_sha256':sha(OUT/'determinism-parent-final.json'),'geometry_change':'removed regular projecting repair rings; entry and roof maintained; local glass depth retained from partial04','material_change':'warmer aggregate, stronger fine relief, uneven near-flush seam repairs authored in UV1 albedo; no photo pixels','limitations':['repairs remain too regular relative to reference','windows/reflections and facade rhythm still differ','entrance patina still geometric','hidden faces are artistic approximation','Godot integration/performance and aesthetic approval pending'],'historical_partial':'final-review-04.json and final/ are partial regular-frame study, not current model evidence'}
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'checkpoint':str(dest),'models':[(r['variant'],r['model_sha256']) for r in manifest['records']],'tests':13,'renders':report['renders'],'boards':list(report['boards'])},indent=2))
if __name__=='__main__':publish()
