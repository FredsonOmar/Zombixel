"""Prepare reference and controlled comparisons; publish only after visual inspection."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,datetime,re,sys,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-06'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    data=json.loads((OUT/'final/manifest.json').read_text());assert len(data['records'])==2
    prior=json.loads((OUT/'baseline-review05/output/soviet-housing-video-exterior/review-05/final/manifest.json').read_text())
    for row in data['records']:
        assert sha(row['model'])==row['model_sha256'];assert len(row['renders'])==5
        views={v['view']:v for v in row['renders']};assert set(views)=={'full','roof','entrada','sacadas','hero_vertical'}
        old=next(r for r in prior['records'] if r['variant']==row['variant'])
        for v in row['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
            before=next(p for p in old['renders'] if p['view']==v['view'])
            for field in ('camera_xyz','target_xyz','lens_mm'):assert before[field]==v[field]
    snap=json.loads((OUT/'baseline-review05/snapshot.json').read_text());assert len(snap)==41
    for e in snap.values():assert sha(e['snapshot'])==e['sha256']
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for p,h in protected.items():assert sha(p)==h
    log=(OUT/'test-final.log').read_text();count=int(re.search(r'Ran (\d+) tests',log).group(1));assert count>0 and log.rstrip().endswith('OK')
    deterministic=json.loads((OUT/'determinism-final.json').read_text());assert deterministic['identical'] and deterministic['exit_code']==0 and deterministic['fresh_process']
    for p,h in deterministic['hashes'].items():assert sha(p)==h
    return data,protected,count
BOARDS=('antes05-depois06.jpg','referencia-modelo-final06.jpg','detalhe-sacada06.jpg','dez-vistas-final06.jpg')
def prepare():
    data,_,_=verify();font=ImageFont.truetype('arial.ttf',24)
    rec=next(r for r in data['records'] if r['variant']=='video_envelhecido');views={v['view']:v['path'] for v in rec['renders']}
    baseline=OUT/'baseline-review05/output/soviet-housing-video-exterior/review-05/final'
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    def pair(a,b,labels,name):
        a=Image.open(a).convert('RGB');b=Image.open(b).convert('RGB');assert a.size==b.size==(576,1024)
        board=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(board)
        for x,label in zip((8,600),labels):draw.text((x,8),label,font=font,fill='#161616')
        board.paste(a,(8,48));board.paste(b,(592,48));board.save(OUT/name,quality=95)
    pair(baseline/'video_envelhecido_hero_vertical.png',views['hero_vertical'],('Revisão 05','Revisão 06 — mesma câmera/luz'),BOARDS[0])
    pair(reference,views['hero_vertical'],('Referência — quadro 03','Modelo — revisão 06'),BOARDS[1])
    # Detail pair is the same fixed camera; crop only for legibility and label it.
    before=Image.open(baseline/'video_envelhecido_sacadas.png').convert('RGB').crop((450,140,700,395)).resize((500,510))
    after=Image.open(views['sacadas']).convert('RGB').crop((450,140,700,395)).resize((500,510))
    board=Image.new('RGB',(1024,566),'#ece9e2');draw=ImageDraw.Draw(board)
    draw.text((8,8),'05 — detalhe ampliado',font=font,fill='#161616');draw.text((520,8),'06 — fechamento azul/branco',font=font,fill='#161616')
    board.paste(before,(8,48));board.paste(after,(516,48));board.save(OUT/BOARDS[2],quality=95)
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for row,key in enumerate(('video_conservado','video_envelhecido')):
        rec=next(r for r in data['records'] if r['variant']==key)
        for col,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            im=Image.open(next(v['path'] for v in rec['renders'] if v['view']==view)).convert('RGB');im.thumbnail((350,440))
            sheet.paste(im,(col*360+(360-im.width)//2,row*500+48+(440-im.height)//2));draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/BOARDS[3],quality=95);print('PREPARED',BOARDS)
def publish():
    dest=OUT/'final-review-06.json'
    if dest.exists():raise RuntimeError('Immutable checkpoint exists')
    data,protected,count=verify();sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for row in data['records']:
        a=Audit(Path(row['model']));result=a.run();assert not result['errors'];assert a.stats['degenerate_triangles']==0;basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':row['variant'],'sha256':row['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'tangents':basis,'warnings':result['warnings']})
    baseline=json.loads((OUT/'baseline-review05/output/soviet-housing-video-exterior/review-05/final-review-05.json').read_text());prior={Path(r['model']).name:r['model_sha256'] for r in baseline['records']}
    pending=[]
    for row in data['records']:
        source=Path(row['model']);target=ROOT/'assets/environment_3d/soviet_housing'/source.name;assert sha(target)==prior[source.name]
        temp=target.with_suffix('.review06.tmp');assert not temp.exists();temp.write_bytes(source.read_bytes());assert sha(temp)==row['model_sha256'];pending.append((row,target,temp))
    for row,target,temp in pending:
        os.replace(temp,target);assert sha(target)==row['model_sha256'];row['candidate']=row['model'];row['model']=str(target)
    report={'created':datetime.datetime.now().isoformat(),'status':'bounded exterior increment verified; goal not complete, aesthetic approval pending','records':data['records'],'metrics':metrics,'tests_passed':count,'render_count':sum(len(r['renders']) for r in data['records']),'protected_models':protected,'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')},'baseline05_files_verified':41,'boards':{n:sha(OUT/n) for n in BOARDS},'test_log_sha256':sha(OUT/'test-final.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'determinism_sha256':sha(OUT/'determinism-final.json'),'changes':['one right balcony level: real closed blue parapet and opaque white side above, replacing open railing','front remains glazed; original generic repeated paint chips omitted from this panel'],'limitations':['opaque opposite side hidden in video is inferred','front layout partly occluded and not exact reconstruction','other balconies, wall rhythm, glass, entrance wear and perspective still differ','Godot, gameplay integration, collision, runtime optimization and aesthetic approval pending'],'reference_rights':'unknown; study reference only; no video pixels embedded'}
    dest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps({'published':str(dest),'tests':count,'renders':report['render_count'],'metrics':metrics},indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--prepare']:prepare()
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('Use --prepare then inspect, then --publish')
