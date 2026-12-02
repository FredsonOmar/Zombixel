"""Freeze current review03 artifacts and honest visual comparison evidence."""
import hashlib,json,re,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
OUT=ROOT/'output/soviet-housing-video-exterior/review-03'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=OUT/'final-review-03.json'
    if target.exists():raise FileExistsError('Frozen round cannot be overwritten')
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    manifest=json.loads((OUT/'final/manifest.json').read_text());rows={r['variant']:r for r in manifest['records']}
    baseline_root=OUT/'baseline-review02';old=json.loads((baseline_root/'output/soviet-housing-video-exterior/review-02/final/new/manifest.json').read_text());before={r['variant']:r for r in old['records']}
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert all(sha(p)==h for p,h in protected.items())
    snapshots=json.loads((baseline_root/'snapshot.json').read_text());assert all(sha(v['snapshot'])==v['sha256'] for v in snapshots.values())
    for row in rows.values():
        assert sha(row['model'])==row['model_sha256']
        assert {r['view'] for r in row['renders']}=={'full','roof','entrada','sacadas','hero_vertical'}
        views={v['view']:v for v in row['renders']}
        for v in row['renders']:
            assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
        for v in before[row['variant']]['renders']:
            assert v['camera_xyz']==views[v['view']]['camera_xyz'] and v['target_xyz']==views[v['view']]['target_xyz']
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
    board=Image.new('RGB',(1192,1134),'#e7e3dc');d=ImageDraw.Draw(board)
    d.text((14,12),'Referência do vídeo — 00:03',font=font(28),fill='#222820')
    d.text((610,12),'Modelo — revisão 03',font=font(28),fill='#222820')
    ref=Image.open(reference).convert('RGB');ref.load();assert ref.size==(576,1024);board.paste(ref,(8,64))
    hero=next(v for v in rows['video_envelhecido']['renders'] if v['view']=='hero_vertical')
    image=Image.open(hero['path']).convert('RGB');image.load();assert image.size==(576,1024);board.paste(image,(608,64))
    d.text((14,1095),'Perspectiva aproximada; luz suavizada apenas nesta vista adicional. Não é equivalência perfeita.',font=font(21),fill='#303930')
    p=OUT/'referencia-modelo-final03.jpg';board.save(p,quality=96);boards=[{'path':str(p),'sha256':sha(p)}]
    comp=Image.new('RGB',(1800,1330),'#e7e3dc');d=ImageDraw.Draw(comp)
    d.text((16,10),'Comparação de geometria — mesma câmera e luz',font=font(34),fill='#222820')
    for col,version in enumerate(('02','03')):
        x=col*900;d.text((x+16,64),'Antes — revisão 02' if version=='02' else 'Depois — revisão 03',font=font(29),fill='#222820')
        source=before['video_envelhecido'] if version=='02' else rows['video_envelhecido'];views={v['view']:v for v in source['renders']}
        for row,key in enumerate(('entrada','sacadas')):
            path=baseline_root/'output/soviet-housing-video-exterior/review-02/final/new'/Path(views[key]['path']).name if version=='02' else Path(views[key]['path'])
            assert sha(path)==views[key]['sha256'];im=Image.open(path).convert('RGB');im.thumbnail((884,560));comp.paste(im,(x+8,110+row*590));d.text((x+16,674+row*590),key.capitalize(),font=font(22),fill='#303930')
    p=OUT/'antes02-depois03-final.jpg';comp.save(p,quality=95);boards.append({'path':str(p),'sha256':sha(p)})
    contact=Image.new('RGB',(1600,1700),'#e7e3dc');d=ImageDraw.Draw(contact)
    for col,c in enumerate(('conservado','envelhecido')):
        views={v['view']:v for v in rows['video_'+c]['renders']}
        for row,key in enumerate(('full','roof','entrada','sacadas','hero_vertical')):
            im=Image.open(views[key]['path']).convert('RGB');im.thumbnail((790,300));x=col*800;y=row*340;contact.paste(im,(x+5,y+32));d.text((x+8,y+4),c+' / '+key,font=font(22),fill='#222820')
    p=OUT/'dez-vistas-final03.jpg';contact.save(p,quality=95);boards.append({'path':str(p),'sha256':sha(p)})
    items=[]
    for c in ('conservado','envelhecido'):
        r=rows['video_'+c];path=Path(r['model']);a=Audit(path);audit=a.run();assert not audit['errors']
        points=[p for m in a.doc['meshes'] for prim in m['primitives'] for p in a.accessor(prim['attributes']['POSITION'])[1]]
        lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
        items.append({'condition':c,'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'statistics':a.stats,'bounds_min':lo,'bounds_max':hi,'renders':r['renders'],'errors':audit['errors']})
    log=(OUT/'test-parent-final.log').read_text();assert re.search(r'\bOK\s*$',log);tests=int(re.search(r'Ran (\d+) tests',log)[1])
    shared={n:sha(ROOT/'ferramentas/soviet_housing'/n)==sha(OUT.parent/'source-before'/n) for n in ('build.py','materials.py','render.py','rooftop.py')};assert all(shared.values())
    data={'round':'final-review-03','status':'produced with reservations; exact equivalence to video not achieved','items':items,'reference':{'path':str(reference),'sha256':sha(reference),'scope':'frame03 primary; complementary same-shot frames2500/2800/3000; 3200/3500/3800 are another building'},'boards':boards,'resource_tests':tests,'test_log':'test-parent-final.log','determinism':json.loads((OUT/'determinism-parent-final.json').read_text()),'shared_sources_unchanged':shared,'protected_other_models':protected,'baseline02_files_verified':len(snapshots),'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in Path(__file__).parent.glob('*.py')},'method':'local script-authored exterior, original procedural materials, Mixar reimports; no video pixels in model textures','changes':['wide teal sheet panels with depth returns rather than narrow columns','thin broader canopy, luminous diffuser, recessed access and static open leaf','larger lateral equipment housing and unlettered notice panel','more vertical window apertures verified on actual triangles','localized balcony depth/division changes, original warm aggregate normal/albedo at matching scale','one static exterior equipment case with measured bracket/foot contact'],'limits':['not the same complete building: original54x9 volume retained, hidden elevations artistic','perspective approximate, not photogrammetric camera calibration','reference hero has softer light, intentionally separate from matched A/B views','no reference vegetation/bench/paving copied, actual glass/reflections and irregular patina still differ','static leaf does not imply animation/accessibility/navigation or complete internal vestibule','finite triangle rays are not collision/structural certification','Godot import/integration/performance pending, no aesthetic approval'],'historical_partial_evidence':'manifest.json/comparison_manifest.json and unqualified images at review03 root belong to worker partial; current evidence is final/manifest.json plus this frozen file','aesthetic_approval':False,'perfect_match':False,'godot_import':False,'runtime_integration':False}
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'manifest':str(target),'tests':tests,'items':[{k:e[k] for k in ('condition','statistics','bytes','sha256')} for e in items],'boards':boards},indent=2))


if __name__=='__main__':main()
