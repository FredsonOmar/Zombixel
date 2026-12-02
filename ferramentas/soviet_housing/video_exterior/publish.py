"""Publish immutable video-exterior study review, from current-hash GLB renders."""
import hashlib,json,re,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
from materials import source_records
OUT=ROOT/'output/soviet-housing-video-exterior';RENDERS=OUT/'renders'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    target=OUT/'video-exterior-review-01.json'
    if target.exists():raise FileExistsError('Published round immutable; use a new round for new appearance')
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    previous=json.loads((OUT/'protected-before.json').read_text())
    assert len(previous)==14 and all(sha(p)==h for p,h in previous.items())
    render_manifest=json.loads((RENDERS/'manifest.json').read_text());rows={r['variant']:r for r in render_manifest['records']}
    for row in rows.values():
        assert sha(row['model'])==row['model_sha256']
        for v in row['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
    baseline={v['view']:v for v in rows['conservado']['renders']}
    revised={v['view']:v for v in rows['video_conservado']['renders']}
    aged={v['view']:v for v in rows['video_envelhecido']['renders']}
    for group in (baseline,aged):
        for key,v in group.items():
            assert v['camera_xyz']==revised[key]['camera_xyz'] and v['target_xyz']==revised[key]['target_xyz']
    def font(n,bold=False):return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),n)
    # Details dominate this review: whole-building thumbnails cannot establish finish.
    board=Image.new('RGB',(1800,1300),'#e9e6de');draw=ImageDraw.Draw(board)
    draw.text((18,10),'Revisão exterior guiada pelo vídeo — mesma câmera e luz',font=font(33,True),fill='#202520')
    for col,(views,label) in enumerate(((baseline,'ANTES — modelo anterior'),(revised,'DEPOIS — conservado revisado'))):
        x=col*900
        draw.text((x+18,61),label,font=font(29,True),fill='#202520')
        for row,key in enumerate(('entrada','sacadas')):
            y=108+row*584;im=Image.open(views[key]['path']).convert('RGB');im=ImageOps.contain(im,(884,560),Image.Resampling.LANCZOS)
            board.paste(im,(x+8,y));draw.text((x+18,y+560),'Entrada e revestimento' if key=='entrada' else 'Sacadas e caixilhos',font=font(21),fill='#363b34')
    draw.text((18,1273),'Geometria local autoral · adaptação, não cópia exata do edifício filmado · estética e Godot pendentes',font=font(20),fill='#363b34')
    board_path=RENDERS/'antes-depois-revisado-01.jpg';board.save(board_path,quality=95)
    conditions=Image.new('RGB',(1800,1270),'#e9e6de');d=ImageDraw.Draw(conditions)
    for col,(views,label) in enumerate(((revised,'Conservado'),(aged,'Envelhecido'))):
        x=col*900;d.text((x+18,15),label,font=font(31,True),fill='#202520')
        for row,key in enumerate(('full','roof')):
            im=Image.open(views[key]['path']).convert('RGB');im.thumbnail((884,560));conditions.paste(im,(x+8,65+row*590))
    cond_path=RENDERS/'condicoes-revisadas-01.jpg';conditions.save(cond_path,quality=95)
    review=Image.new('RGB',(1200,1070),'#eeeeea');dr=ImageDraw.Draw(review)
    for i,(variant,key) in enumerate((('video_conservado','full'),('video_conservado','roof'),('video_conservado','entrada'),('video_conservado','sacadas'),('video_envelhecido','full'),('video_envelhecido','roof'),('video_envelhecido','entrada'),('video_envelhecido','sacadas'))):
        view=next(v for v in rows[variant]['renders'] if v['view']==key);im=Image.open(view['path']).convert('RGB');im.thumbnail((390,247));x=(i%3)*400;y=(i//3)*352;review.paste(im,(x,y+40));dr.text((x+7,y+7),variant.replace('video_','')+' / '+key,font=font(18),fill='black')
    all_path=RENDERS/'todos-renders-revisados-01.jpg';review.save(all_path,quality=94)
    items=[]
    for c in ('conservado','envelhecido'):
        record=rows['video_'+c];path=Path(record['model']);a=Audit(path);result=a.run();assert not result['errors']
        positions=[p for mesh in a.doc['meshes'] for prim in mesh['primitives'] for p in a.accessor(prim['attributes']['POSITION'])[1]]
        lo=[min(p[i] for p in positions) for i in range(3)];hi=[max(p[i] for p in positions) for i in range(3)]
        items.append({'condition':c,'model':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'statistics':a.stats,'bounds_min':lo,'bounds_max':hi,'dimensions_xyz':[b-a for a,b in zip(lo,hi)],'renders':record['renders'],'audit_errors':result['errors'],'materials':[m['name'] for m in a.doc['materials']]})
    tests={}
    for name in ('test-final.log','test-prior-base.log','test-prior-roofs.log','test-prior-lengths.log'):
        text=(OUT/name).read_text();assert re.search(r'\bOK\s*$',text);tests[name]=int(re.search(r'Ran (\d+) tests?',text)[1])
    shared={name:sha(ROOT/'ferramentas/soviet_housing'/name)==sha(OUT/'source-before'/name) for name in ('build.py','materials.py','render.py','rooftop.py')}
    assert all(shared.values())
    ref=ROOT/'docs/main/references/soviet-buildings';assert sha(ref/'user-video-common-areas.mp4')=='8f494252b555af66dd3b322bfbb4ba5fac108967c1a5aa7439f13735179329d5'
    boards=[{'path':str(p),'sha256':sha(p)} for p in (board_path,cond_path,all_path)]
    for p in (board_path,cond_path,all_path):im=Image.open(p);im.load()
    document={'round':'video-exterior-review-01','designs':1,'condition_files':len(items),'method':'original local script-authored geometry; procedural aggregate height/albedo approximation and reused verified project PBR maps; no video pixels in materials','primary_frame':3,'secondary_frame':45,'reference_hashes':{str(p.relative_to(ROOT)):sha(p) for p in (ref/'user-video-common-areas.mp4',ref/'video-exterior-frames/frame-03.png',ref/'video-exterior-frames/frame-45.png')},'items':items,'boards':boards,'baseline_comparison':rows['conservado'],'protected_models':previous,'shared_sources_unchanged':shared,'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in Path(__file__).parent.glob('*.py')},'material_sources':source_records(),'tests':tests,'resource_test_count':sum(tests.values()),'determinism':json.loads((OUT/'determinism-final.json').read_text()),'partial_rejected':'partial-uniform/ holds the previous uniform study, GLBs, source and renders; not delivered as complete','remaining':['user aesthetic/realism acceptance','Godot import and runtime integration','performance/LOD/collision'],'limitations':['original 54 by 9 five-storey volume retained; not surveyed reconstruction of video building','glass/backing and weathering remain simplified; facade repetition remains regular','rough aggregate uses normal mapping, not displaced pebble geometry','paint chips may add cosmetic geometry in aged state; architectural groups identical','finite ray sampling is not collision or structural certification','own offline audit is not Khronos certification','no interior authored; no catalog/gameplay/central executor changes']}
    target.write_text(json.dumps(document,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'round':str(target),'new_models':len(items),'triangles':[e['statistics']['triangles'] for e in items],'images':[e['statistics']['images'] for e in items],'mesh_counts':[e['statistics']['meshes'] for e in items],'resource_tests':document['resource_test_count'],'protected_models':len(previous),'boards':boards},indent=2))


if __name__=='__main__':main()
