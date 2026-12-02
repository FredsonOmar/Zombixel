"""Review09: verify staging, prepare controlled boards, publish only after inspection."""
import json,hashlib,re,sys,os,datetime
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-09';BASE=OUT/'baseline-review08'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
NAMES=('antes08-depois09.jpg','referencia-modelo-final09.jpg','detalhe-janelas09.jpg','dez-vistas-final09.jpg')
def verify():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    data=json.loads((OUT/'final/manifest.json').read_text());assert len(data['records'])==2
    prior=json.loads((BASE/'output/soviet-housing-video-exterior/review-08/final/manifest.json').read_text())
    for row in data['records']:
        assert sha(row['model'])==row['model_sha256'];assert len(row['renders'])==5
        views={v['view']:v for v in row['renders']};assert set(views)=={'full','roof','entrada','sacadas','hero_vertical'}
        old=next(r for r in prior['records'] if r['variant']==row['variant'])
        for v in row['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
            before=next(x for x in old['renders'] if x['view']==v['view'])
            for key in ('camera_xyz','target_xyz','lens_mm'):assert before[key]==v[key]
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==53
    for e in snapshot.values():assert sha(e['snapshot'])==e['sha256']
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for p,h in protected.items():assert sha(p)==h
    log=(OUT/'test-final.log').read_text();tests=int(re.search(r'Ran (\d+) tests',log).group(1));assert tests==25 and log.rstrip().endswith('OK')
    det=json.loads((OUT/'determinism-final.json').read_text());assert det['fresh_process'] and det['identical'] and det['exit_code']==0
    for p,h in det['hashes'].items():assert sha(p)==h
    return data,protected,tests
def prepare():
    data,_,_=verify();font=ImageFont.truetype('arial.ttf',24)
    rec=next(r for r in data['records'] if r['variant']=='video_envelhecido');views={v['view']:v['path'] for v in rec['renders']}
    old=BASE/'output/soviet-housing-video-exterior/review-08/final';ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    def pair(left,right,labels,name):
        a=Image.open(left).convert('RGB');b=Image.open(right).convert('RGB');assert a.size==b.size==(576,1024)
        im=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(im)
        for x,label in zip((8,600),labels):draw.text((x,8),label,font=font,fill='#161616')
        im.paste(a,(8,48));im.paste(b,(592,48));im.save(OUT/name,quality=95)
    pair(old/'video_envelhecido_hero_vertical.png',views['hero_vertical'],('Revisão 08','Revisão 09 — mesma câmera/luz'),NAMES[0])
    pair(ref,views['hero_vertical'],('Referência — quadro 03','Modelo — revisão 09'),NAMES[1])
    a=Image.open(old/'video_envelhecido_hero_vertical.png').convert('RGB').crop((130,150,410,665)).resize((324,596));b=Image.open(views['hero_vertical']).convert('RGB').crop((130,150,410,665)).resize((324,596))
    im=Image.new('RGB',(672,652),'#ece9e2');draw=ImageDraw.Draw(im);draw.text((8,8),'08 — vãos mais altos',font=font,fill='#161616');draw.text((344,8),'09 — proporção revisada',font=font,fill='#161616');im.paste(a,(8,48));im.paste(b,(340,48));im.save(OUT/NAMES[2],quality=95)
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for row,key in enumerate(('video_conservado','video_envelhecido')):
        rec=next(r for r in data['records'] if r['variant']==key)
        for col,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            im=Image.open(next(v['path'] for v in rec['renders'] if v['view']==view)).convert('RGB');im.thumbnail((350,440));sheet.paste(im,(col*360+(360-im.width)//2,row*500+48+(440-im.height)//2));draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/NAMES[3],quality=95);print('PREPARED',NAMES)
def publish():
    target=OUT/'final-review-09.json'
    if target.exists():raise RuntimeError('Immutable review09 already published')
    data,protected,tests=verify();sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for rec in data['records']:
        a=Audit(Path(rec['model']));result=a.run();assert not result['errors'];assert a.stats['degenerate_triangles']==0;basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':rec['variant'],'sha256':rec['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'tangents':basis,'warnings':result['warnings']})
    old=json.loads((BASE/'output/soviet-housing-video-exterior/review-08/final-review-08.json').read_text());old_hash={Path(r['model']).name:r['model_sha256'] for r in old['records']}
    pending=[]
    for rec in data['records']:
        candidate=Path(rec['model']);canonical=ROOT/'assets/environment_3d/soviet_housing'/candidate.name;assert sha(canonical)==old_hash[candidate.name]
        temp=canonical.with_suffix('.review09.tmp');assert not temp.exists();temp.write_bytes(candidate.read_bytes());assert sha(temp)==rec['model_sha256'];pending.append((rec,canonical,temp))
    for rec,canonical,temp in pending:
        os.replace(temp,canonical);assert sha(canonical)==rec['model_sha256'];rec['candidate']=rec['model'];rec['model']=str(canonical)
    report={'created':datetime.datetime.now().isoformat(),'status':'bounded window proportion refinement verified; goal incomplete, aesthetic approval pending','records':data['records'],'metrics':metrics,'tests_passed':tests,'render_count':sum(len(r['renders']) for r in data['records']),'protected_models':protected,'baseline08_files_verified':53,'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')},'boards':{n:sha(OUT/n) for n in NAMES},'test_log_sha256':sha(OUT/'test-final.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'determinism_sha256':sha(OUT/'determinism-final.json'),'reference_ratio_evidence_sha256':sha(OUT/'reference-ratios09.json'),'changes':['central column openings height1.75 to1.37 in arbitrary units with pitch2.7; width and centers unchanged','frames, glass, curtains, sills and sill runoff follow revised apertures','entry08 and balcony06 preserved'],'limits':['manual corner picks and free homography diagnostic, not independent ground truth','height estimate assumes uniform floor pitch and coplanar facade; no physical dimensions or camera calibration','top window extrapolated; neighboring vertical offset not established or changed','facade rhythm, glazing, repairs and other balconies still differ','engine integration, runtime optimization, collision and aesthetic approval pending']}
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps({'published':str(target),'tests':tests,'renders':report['render_count'],'metrics':metrics},indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--prepare']:prepare()
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--prepare, inspect boards, then --publish')
