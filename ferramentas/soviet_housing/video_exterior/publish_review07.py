"""Review07 verification, comparison and guarded publication of inspected staging."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,re,datetime,os,sys
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-07'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
NAMES=('antes06-depois07.jpg','referencia-modelo-final07.jpg','detalhe-entrada07.jpg','dez-vistas-final07.jpg')
def verify():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    data=json.loads((OUT/'final/manifest.json').read_text());assert len(data['records'])==2
    old=json.loads((OUT/'baseline-review06/output/soviet-housing-video-exterior/review-06/final/manifest.json').read_text())
    for rec in data['records']:
        assert sha(rec['model'])==rec['model_sha256'];assert len(rec['renders'])==5
        views={v['view']:v for v in rec['renders']};assert set(views)=={'full','roof','entrada','sacadas','hero_vertical'}
        prior=next(r for r in old['records'] if r['variant']==rec['variant'])
        for v in rec['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
            before=next(t for t in prior['renders'] if t['view']==v['view'])
            for field in ('camera_xyz','target_xyz','lens_mm'):assert before[field]==v[field]
    snapshot=json.loads((OUT/'baseline-review06/snapshot.json').read_text());assert len(snapshot)==45
    for e in snapshot.values():assert sha(e['snapshot'])==e['sha256']
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for p,h in protected.items():assert sha(p)==h
    log=(OUT/'test-final.log').read_text();count=int(re.search(r'Ran (\d+) tests',log).group(1));assert count>0 and log.rstrip().endswith('OK')
    det=json.loads((OUT/'determinism-final.json').read_text());assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    for p,h in det['hashes'].items():assert sha(p)==h
    return data,protected,count
def prepare():
    data,_,_=verify();font=ImageFont.truetype('arial.ttf',24);aged=next(r for r in data['records'] if r['variant']=='video_envelhecido');views={v['view']:v['path'] for v in aged['renders']}
    old=OUT/'baseline-review06/output/soviet-housing-video-exterior/review-06/final';ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    def pair(a,b,labels,name):
        a=Image.open(a).convert('RGB');b=Image.open(b).convert('RGB');assert a.size==b.size==(576,1024)
        im=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(im)
        for x,label in zip((8,600),labels):draw.text((x,8),label,font=font,fill='#161616')
        im.paste(a,(8,48));im.paste(b,(592,48));im.save(OUT/name,quality=95)
    pair(old/'video_envelhecido_hero_vertical.png',views['hero_vertical'],('Revisão 06','Revisão 07 — mesma câmera/luz'),NAMES[0]);pair(ref,views['hero_vertical'],('Referência — quadro 03','Modelo — revisão 07'),NAMES[1])
    before=Image.open(old/'video_envelhecido_entrada.png').convert('RGB').crop((330,305,660,630)).resize((594,585));after=Image.open(views['entrada']).convert('RGB').crop((330,305,660,630)).resize((594,585))
    im=Image.new('RGB',(1212,641),'#ece9e2');draw=ImageDraw.Draw(im);draw.text((8,8),'06 — detalhe ampliado',font=font,fill='#161616');draw.text((614,8),'07 — folha e perdas de pintura',font=font,fill='#161616');im.paste(before,(8,48));im.paste(after,(610,48));im.save(OUT/NAMES[2],quality=95)
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for row,key in enumerate(('video_conservado','video_envelhecido')):
        rec=next(r for r in data['records'] if r['variant']==key)
        for col,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            im=Image.open(next(v['path'] for v in rec['renders'] if v['view']==view)).convert('RGB');im.thumbnail((350,440));sheet.paste(im,(col*360+(360-im.width)//2,row*500+48+(440-im.height)//2));draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/NAMES[3],quality=95);print('PREPARED',NAMES)
def publish():
    dest=OUT/'final-review-07.json'
    if dest.exists():raise RuntimeError('Immutable review exists')
    data,protected,count=verify();sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for rec in data['records']:
        a=Audit(Path(rec['model']));result=a.run();assert not result['errors'];assert a.stats['degenerate_triangles']==0;basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':rec['variant'],'sha256':rec['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'tangents':basis,'warnings':result['warnings']})
    prior=json.loads((OUT/'baseline-review06/output/soviet-housing-video-exterior/review-06/final-review-06.json').read_text());hashes={Path(r['model']).name:r['model_sha256'] for r in prior['records']};pending=[]
    for rec in data['records']:
        source=Path(rec['model']);target=ROOT/'assets/environment_3d/soviet_housing'/source.name;assert sha(target)==hashes[source.name];temp=target.with_suffix('.review07.tmp');assert not temp.exists();temp.write_bytes(source.read_bytes());assert sha(temp)==rec['model_sha256'];pending.append((rec,target,temp))
    for rec,target,temp in pending:
        os.replace(temp,target);assert sha(target)==rec['model_sha256'];rec['candidate']=rec['model'];rec['model']=str(target)
    report={'created':datetime.datetime.now().isoformat(),'status':'bounded increment verified; goal incomplete; aesthetic approval pending','records':data['records'],'metrics':metrics,'tests_passed':count,'render_count':sum(len(r['renders']) for r in data['records']),'protected_models':protected,'baseline06_files_verified':45,'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')},'boards':{n:sha(OUT/n) for n in NAMES},'test_log_sha256':sha(OUT/'test-final.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'determinism_sha256':sha(OUT/'determinism-final.json'),'changes':['primary posed leaf brown rather than teal; scalar painted colour, material type not verified from video','primary rectangular raised chips removed, replaced by irregular asymmetric UV1 albedo losses','leaf pose, architectural geometry outside allowed cosmetic losses and all other families preserved'],'limitations':['paint losses remain artistic and albedo-only','door pose and proportions still approximate','other entrances remain original approximation','facade rhythm, repairs, glazing, balconies and perspective still differ','Godot, collision, runtime optimization and integration pending'],'reference_rights':'unknown; study only; no source pixels in materials'}
    dest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps({'published':str(dest),'tests':count,'renders':report['render_count'],'metrics':metrics},indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--prepare']:prepare()
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--prepare, inspect, then --publish')
