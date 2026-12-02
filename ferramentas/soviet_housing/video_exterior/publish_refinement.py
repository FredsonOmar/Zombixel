"""Freeze final refinement evidence and matched 01-to-02 boards."""
import hashlib,json,re,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
OUT=ROOT/'output/soviet-housing-video-exterior';ROUND=OUT/'review-02';NEW=ROUND/'final/new'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=ROUND/'final-review-02.json'
    if target.exists():raise FileExistsError('Published refinement immutable')
    assert json.loads((ROUND/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    protected=json.loads((OUT/'protected-before.json').read_text());assert all(sha(p)==h for p,h in protected.items())
    old=json.loads((ROUND/'old/manifest.json').read_text());new=json.loads((NEW/'manifest.json').read_text())
    before={r['variant']:r for r in old['records']};after={r['variant']:r for r in new['records']}
    all_records=[]
    for version,rows in (('01',before),('02',after)):
        for key,row in rows.items():
            assert sha(row['model'])==row['model_sha256']
            for v in row['renders']:
                assert sha(v['path'])==v['sha256'];im=Image.open(v['path']);im.load()
            all_records.append({'version':version,**row})
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
    boards=[]
    for condition in ('conservado','envelhecido'):
        key='video_'+condition;board=Image.new('RGB',(1800,1300),'#e8e5df');d=ImageDraw.Draw(board)
        d.text((18,12),'Acabamento — '+condition+' · revisão 01 → 02',font=font(33),fill='#202820')
        for col,(rows,label) in enumerate(((before,'ANTES — revisão 01'),(after,'DEPOIS — revisão 02'))):
            x=col*900;d.text((x+18,66),label,font=font(28),fill='#202820');views={v['view']:v for v in rows[key]['renders']}
            for row,view in enumerate(('entrada','sacadas')):
                image=Image.open(views[view]['path']).convert('RGB');image=ImageOps.contain(image,(884,560),Image.Resampling.LANCZOS);board.paste(image,(x+8,110+row*582))
                d.text((x+18,670+row*582),view.capitalize(),font=font(20),fill='#40483f')
        d.text((18,1272),'Geometria preservada · mesmas câmeras/luz · alteração de material, não aprovação de realismo',font=font(20),fill='#40483f')
        p=ROUND/('comparacao-final-'+condition+'-02.jpg');board.save(p,quality=95);im=Image.open(p);im.load();boards.append({'path':str(p),'sha256':sha(p)})
    overview=Image.new('RGB',(1600,1190),'#e8e5df');d=ImageDraw.Draw(overview)
    d.text((16,10),'Revisão 02 — conservado e envelhecido',font=font(30),fill='#202820')
    for col,key in enumerate(('video_conservado','video_envelhecido')):
        views={v['view']:v for v in after[key]['renders']}
        for row,view in enumerate(('full','roof')):
            im=Image.open(views[view]['path']).convert('RGB');im.thumbnail((790,530));overview.paste(im,(col*800,60+row*560))
    p=ROUND/'visao-geral-final-02.jpg';overview.save(p,quality=94);boards.append({'path':str(p),'sha256':sha(p)})
    contact=Image.new('RGB',(1600,1320),'#e8e5df');d=ImageDraw.Draw(contact)
    for col,key in enumerate(('video_conservado','video_envelhecido')):
        views={v['view']:v for v in after[key]['renders']}
        for row,name in enumerate(('full','roof','entrada','sacadas')):
            im=Image.open(views[name]['path']).convert('RGB');im.thumbnail((790,292));x=col*800;y=row*330;contact.paste(im,(x,y+30));d.text((x+7,y+2),key.replace('video_','')+' / '+name,font=font(21),fill='#202820')
    p=ROUND/'oito-renders-final-02.jpg';contact.save(p,quality=94);boards.append({'path':str(p),'sha256':sha(p)})
    models=[]
    for condition in ('conservado','envelhecido'):
        row=after['video_'+condition];p=Path(row['model']);a=Audit(p);audit=a.run();assert not audit['errors']
        models.append({'condition':condition,'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'stats':a.stats,'audit_errors':audit['errors']})
    text=(ROUND/'test-final-parent.log').read_text();assert re.search(r'\bOK\s*$',text);count=int(re.search(r'Ran (\d+) tests',text)[1])
    shared={n:sha(ROOT/'ferramentas/soviet_housing'/n)==sha(OUT/'source-before'/n) for n in ('build.py','materials.py','render.py','rooftop.py')};assert all(shared.values())
    snapshot=json.loads((OUT/'previous-review-01/snapshot.json').read_text());assert all(sha(v['snapshot'])==v['sha256'] for v in snapshot.values())
    data={'round':'final-review-02','scope':'material-only continuation, no geometric changes or new buildings','models':models,'preserved_previous_models':len(protected),'protected_hashes':protected,'shared_sources_unchanged':shared,'revision01_snapshot_files_verified':len(snapshot),'geometry_positions_indices_normals_transforms_uv0_tangents_identical_to_01':True,'added_attributes':{'TEXCOORD_1':['exposed_aggregate_facade','blue_green_entrance_metal']},'material_change':'nonrepeating 72x16.1-unit facade exposure atlas and contact-wear door atlas on UV1; existing tile normal/roughness and tangent UV0 preserved','maps':'original procedural aggregate and exposure, no reference pixels; microtexture remains periodic','resource_tests':count,'test_log':'test-final-parent.log','determinism':json.loads((ROUND/'determinism-parent-final.json').read_text()),'render_records':all_records,'boards':boards,'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in Path(__file__).parent.glob('*.py')},'aesthetic_approval':False,'godot_import':False,'runtime_integration':False,'limitations':['improvement subtle at whole-building scale; viewed details are needed','micrograin is still periodic and geometrical facade still regular','cosmetic stains are art-directed, not physical erosion simulation','existing repeated paint-loss polygons and simple glazing preserved by geometry scope','historical review01 manifests retain historical hashes; current evidence is this document']}
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'manifest':str(target),'models':models,'tests':count,'boards':boards},indent=2))


if __name__=='__main__':main()
