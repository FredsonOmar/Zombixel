"""Verify and publish one bounded primary glass study; no Godot/catalog/gameplay writes."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-12'
BASE=OUT/'baseline-review11'
OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']==OWNER
    assert json.loads((OUT.parent/'production-claim.json').read_text())['owner']==OWNER
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==77
    for relative,row in snapshot.items():
        assert sha(row['snapshot'])==row['sha256']
        if relative not in {'ferramentas/soviet_housing/video_exterior/build.py','ferramentas/soviet_housing/video_exterior/start_review12.py'}:assert sha(ROOT/relative)==row['sha256'],relative
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    assert all(sha(p)==value for p,value in protected.items())
    det=json.loads((OUT/'determinism-final12.json').read_text())
    assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    required={'ferramentas/soviet_housing/video_exterior/'+name for name in ('build.py','finishes.py','macro_fields.py','panel_finish07.py','joint_finish11.py','test_fidelity12.py','capture_final12.py','boards_review12.py','determinism12.py')}
    required.update({'ferramentas/soviet_housing/materials.py','ferramentas/build_ak47_classic.py'})
    assert required <= det['source_hashes'].keys(),'Incomplete reconstruction recipe receipt'
    for p,value in det['source_hashes'].items():assert sha(ROOT/p)==value,p
    for row in det['models']:assert sha(row['candidate'])==sha(row['rebuilt'])==row['sha256']
    text=(OUT/'test-green-initial.log').read_text();assert int(re.search(r'Ran (\d+) tests',text).group(1))==19 and text.rstrip().endswith('OK')
    gate=(OUT/'test-publisher12.log').read_text();assert int(re.search(r'Ran (\d+) tests',gate).group(1))==2 and gate.rstrip().endswith('OK')
    boards=json.loads((OUT/'boards12.json').read_text());assert len(boards)==4
    for name,value in boards.items():
        assert sha(OUT/name)==value
        with Image.open(OUT/name) as im:im.load()
    manifest=json.loads((OUT/'final/manifest.json').read_text());assert len(manifest['records'])==2
    prior=json.loads((BASE/'output/soviet-housing-video-exterior/review-11/final/manifest.json').read_text())
    images=[]
    for row in manifest['records']:
        assert Path(row['model']).parent==OUT/'candidate'
        assert sha(row['model'])==row['model_sha256']
        old=next(r for r in prior['records'] if r['variant']==row['variant'])
        assert {v['view'] for v in row['renders']}=={'full','roof','entrada','sacadas','hero_vertical'}
        for v in row['renders']:
            assert sha(v['path'])==v['sha256']
            before=next(x for x in old['renders'] if x['view']==v['view'])
            assert all(v[k]==before[k] for k in ('camera_xyz','target_xyz','lens_mm'))
            with Image.open(v['path']) as im:
                im.load();assert im.size==((576,1024) if v['view']=='hero_vertical' else (1200,760))
            images.append({'path':v['path'],'sha256':v['sha256'],'model_sha256':row['model_sha256']})
    return manifest,protected,boards,images,snapshot

def publish():
    target=OUT/'final-review-12.json'
    assert not target.exists(),'Immutable review12 already published'
    manifest,protected,boards,images,snapshot=verify()
    sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for row in manifest['records']:
        a=Audit(Path(row['model']));result=a.run();assert not result['errors'] and a.stats['degenerate_triangles']==0
        tangents=audit_tangent_basis(a);assert tangents['passed']
        metrics.append({'variant':row['variant'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'sha256':row['model_sha256'],'tangents':tangents,'warnings':result['warnings']})
    prepared=[]
    for row in manifest['records']:
        candidate=Path(row['model']);canonical=ROOT/'assets/environment_3d/soviet_housing'/candidate.name
        entry=snapshot[canonical.relative_to(ROOT).as_posix()]
        assert sha(canonical)==entry['sha256'],'Canonical drift'
        temporary=canonical.with_suffix('.review12.tmp');assert not temporary.exists()
        temporary.write_bytes(candidate.read_bytes());assert sha(temporary)==row['model_sha256']
        prepared.append((row,canonical,temporary,Path(entry['snapshot'])))
    done=[]
    try:
        for row,canonical,temporary,previous in prepared:
            os.replace(temporary,canonical);done.append((canonical,previous))
            assert sha(canonical)==row['model_sha256']
            row['candidate']=row['model'];row['model']=str(canonical)
        report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'limited primary glass contrast refinement; goal incomplete; user aesthetic approval pending','records':manifest['records'],'metrics':metrics,'tests_passed':19,'render_count':len(images),'pixel_review':{'reviewed_by':'parent exact final image pixels','renders':images,'scope':'Slightly stronger central pane/frame contrast; simplified alpha glass still uniform and blue in the current lighting.'},'boards':boards,'protected_models':protected,'baseline11_files_verified':77,'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in Path(__file__).parent.glob('*.py')},'test_log_sha256':sha(OUT/'test-green-initial.log'),'render_manifest_sha256':sha(OUT/'final/manifest.json'),'determinism_sha256':sha(OUT/'determinism-final12.json'),'changes':['Only two primary_window_glazing material factors changed: darker neutral base, higher alpha and reduced scalar roughness.','All meshes, attributes, nodes, indices and binary buffers exactly match review11.','All30embedded image payloads and all other materials preserved.'],'limits':['Material factors are artistic approximations, not measured optical properties.','Glass remains uniform/blue from the unchanged presentation; no actual trees or room reflections reconstructed.','Continuous joints/repairs, adjacent balcony configuration and perspective still differ.','No user aesthetic acceptance, Godot import/runtime, optimization or complete collision validation.','Central STOP preserved; regression not rerun or declared GREEN.']}
        target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    except BaseException:
        for canonical,previous in reversed(done):
            canonical.write_bytes(previous.read_bytes());assert sha(canonical)==sha(previous)
        raise
    print(json.dumps({'published':str(target),'tests':19,'renders':len(images),'metrics':metrics},indent=2))

if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        data,protected,boards,images,snapshot=verify();print(json.dumps({'verified_models':len(data['records']),'renders':len(images),'boards':len(boards),'protected':len(protected),'snapshots':len(snapshot)},indent=2))
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--verify or --publish after visual inspection')
