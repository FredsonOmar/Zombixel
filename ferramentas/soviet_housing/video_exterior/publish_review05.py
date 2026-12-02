"""Prepare immutable review05 visual evidence, then guarded canonical publication."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,datetime,sys,re,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-05'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    manifest=json.loads((OUT/'final/manifest.json').read_text());assert len(manifest['records'])==2
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for p,h in protected.items():assert sha(p)==h
    snapshot=json.loads((OUT/'baseline-review04b/snapshot.json').read_text());assert len(snapshot)==36
    for e in snapshot.values():assert sha(e['snapshot'])==e['sha256']
    old=json.loads((OUT/'baseline-review04b/output/soviet-housing-video-exterior/review-04/final-parent/manifest.json').read_text())
    for rec in manifest['records']:
        assert sha(rec['model'])==rec['model_sha256'];assert {v['view'] for v in rec['renders']}=={'full','roof','entrada','sacadas','hero_vertical'}
        prior=next(r for r in old['records'] if r['variant']==rec['variant'])
        for v in rec['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
            p=next(p for p in prior['renders'] if p['view']==v['view'])
            for key in ('camera_xyz','target_xyz','lens_mm'):assert p[key]==v[key]
    log=(OUT/'test-parent-complete.log').read_text();count=int(re.search(r'Ran (\d+) tests',log).group(1));assert count>0 and log.rstrip().endswith('OK')
    rebuild=json.loads((OUT/'determinism-parent-final.json').read_text());assert rebuild['identical'] and rebuild['fresh_process'] and rebuild['exit_code']==0
    for p,h in rebuild['hashes'].items():assert sha(p)==h
    return manifest,protected,count
def prepare():
    manifest,_,_=verify();font=ImageFont.truetype('arial.ttf',24)
    aged=next(r for r in manifest['records'] if r['variant']=='video_envelhecido');new=next(v['path'] for v in aged['renders'] if v['view']=='hero_vertical')
    old=OUT/'baseline-review04b/output/soviet-housing-video-exterior/review-04/final-parent/video_envelhecido_hero_vertical.png';ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    def board(a,b,labels,name):
        a=Image.open(a).convert('RGB');b=Image.open(b).convert('RGB');assert a.size==b.size==(576,1024)
        result=Image.new('RGB',(1176,1084),'#ece9e2');draw=ImageDraw.Draw(result)
        for text,x in zip(labels,(8,600)):draw.text((x,8),text,font=font,fill='#161616')
        result.paste(a,(8,48));result.paste(b,(592,48));result.save(OUT/name,quality=95)
    board(old,new,('Revisão 04b','Revisão 05 — mesma câmera/luz'),'antes04b-depois05.jpg')
    board(ref,new,('Referência — quadro 03','Revisão 05 — perspectiva aproximada'),'referencia-modelo-final05.jpg')
    sheet=Image.new('RGB',(1800,1000),'#ece9e2');draw=ImageDraw.Draw(sheet)
    for row,key in enumerate(('video_conservado','video_envelhecido')):
        rec=next(r for r in manifest['records'] if r['variant']==key)
        for col,view in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            im=Image.open(next(v['path'] for v in rec['renders'] if v['view']==view)).convert('RGB');im.thumbnail((350,440))
            sheet.paste(im,(col*360+(360-im.width)//2,row*500+48+(440-im.height)//2));draw.text((col*360+8,row*500+8),key[6:]+' — '+view,font=font,fill='#161616')
    sheet.save(OUT/'dez-vistas-final05.jpg',quality=95)
    print('BOARDS_PREPARED',str(OUT))
def publish():
    target=OUT/'final-review-05.json'
    if target.exists():raise RuntimeError('Immutable review05 already published')
    manifest,protected,count=verify()
    sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    audits=[]
    for rec in manifest['records']:
        a=Audit(Path(rec['model']));result=a.run();assert result['errors']==[];assert a.stats['degenerate_triangles']==0
        basis=audit_tangent_basis(a);assert basis['passed']
        audits.append({'variant':rec['variant'],'sha256':rec['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':Path(rec['model']).stat().st_size,'tangents':basis,'warnings':result['warnings']})
    boards={n:sha(OUT/n) for n in ('antes04b-depois05.jpg','referencia-modelo-final05.jpg','dez-vistas-final05.jpg')}
    previous=json.loads((OUT/'baseline-review04b/output/soviet-housing-video-exterior/review-04/final-review-04b.json').read_text())
    prior={Path(r['model']).name:r['model_sha256'] for r in previous['records']}
    staged=[]
    for rec in manifest['records']:
        candidate=Path(rec['model']);canonical=ROOT/'assets/environment_3d/soviet_housing'/candidate.name
        assert sha(canonical)==prior[candidate.name],'Canonical changed since baseline'
        temp=canonical.with_suffix('.review05.tmp');assert not temp.exists()
        temp.write_bytes(candidate.read_bytes());assert sha(temp)==rec['model_sha256'];staged.append((rec,canonical,temp))
    for rec,canonical,temp in staged:
        os.replace(temp,canonical);assert sha(canonical)==rec['model_sha256']
        rec['candidate']=rec['model'];rec['model']=str(canonical)
    report={'created':datetime.datetime.now().isoformat(),'status':'verified bounded visual increment, goal incomplete, no aesthetic approval','records':manifest['records'],'metrics':audits,'tests_passed':count,'render_count':sum(len(r['renders']) for r in manifest['records']),'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py')},'protected_models':protected,'baseline04b_files_verified':36,'manifest_sha256':sha(OUT/'final/manifest.json'),'test_log':str(OUT/'test-parent-complete.log'),'test_log_sha256':sha(OUT/'test-parent-complete.log'),'determinism_sha256':sha(OUT/'determinism-parent-final.json'),'boards':boards,'changes':['four central windows: two tall panes, slim frames, no arbitrary half transom','neighboring transoms now terminate at divider without overshoot','central neutral low-opacity core glTF glazing; no image-based fake reflections'],'limits':['glass still reflects simplified sky and lacks real environment','top central window configuration extrapolated from lower visible windows','neighboring layouts not reconstructed exactly','balconies, panel repair rhythm, entrance wear and perspective remain different','Godot import, runtime cost, collision, integration and aesthetic approval pending'],'reference_rights':'unknown; reference only; no video pixels embedded'}
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'published':str(target),'tests':count,'renders':report['render_count'],'metrics':audits},indent=2))
if __name__=='__main__':
    if sys.argv[1:] == ['--prepare']:prepare()
    elif sys.argv[1:] == ['--publish']:publish()
    else:raise SystemExit('Use --prepare, inspect boards, then --publish')
