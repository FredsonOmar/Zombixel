"""Publish the bounded review15 central internal-return finish after exact-image inspection."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-15'
BASE=OUT/'baseline-review14'
OWNER='soviet-housing-conversation-video-exterior'
REQUIRED_VIEWS={'entrada','hero_vertical'}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    for path in (OUT/'production-claim.json',OUT.parent/'production-claim.json'):
        assert json.loads(path.read_text())['owner']==OWNER
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==102
    allowed={'ferramentas/soviet_housing/video_exterior/build.py'}
    for rel,row in snapshot.items():
        assert sha(row['snapshot'])==row['sha256']
        if rel not in allowed:assert sha(ROOT/rel)==row['sha256'],rel
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for path,value in protected.items():assert sha(path)==value
    det=json.loads((OUT/'determinism-final15.json').read_text())
    assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    required={'ferramentas/soviet_housing/video_exterior/'+n for n in ('build.py','macro_fields.py','finishes.py','patch_finish13.py','reveal_finish15.py','test_fidelity15.py','capture_final15.py','boards_review15.py','determinism15.py')}
    required.update({'ferramentas/build_ak47_classic.py','ferramentas/soviet_housing/materials.py'})
    assert required<=det['source_hashes'].keys(),'Incomplete recipe receipt'
    for path,value in det['source_hashes'].items():assert sha(ROOT/path)==value,path
    for row in det['models']:assert sha(row['candidate'])==sha(row['rebuilt'])==row['sha256']
    log=(OUT/'test-final.log').read_text();assert int(re.search(r'Ran (\d+) tests',log).group(1))==17 and log.rstrip().endswith('OK')
    boards=json.loads((OUT/'boards15.json').read_text());assert len(boards)==5
    for name,row in boards.items():
        assert sha(OUT/name)==row['sha256']
        with Image.open(OUT/name) as im:im.load()
    manifest=json.loads((OUT/'final/manifest.json').read_text());assert len(manifest['records'])==2
    prior=json.loads((BASE/'output/soviet-housing-video-exterior/review-14/final/manifest.json').read_text())
    viewed=[]
    for row in manifest['records']:
        candidate=Path(row['model']);assert candidate.parent==OUT/'candidate'
        assert sha(candidate)==row['model_sha256']
        before=next(r for r in prior['records'] if r['variant']==row['variant'])
        assert {v['view'] for v in row['renders']}==REQUIRED_VIEWS
        for v in row['renders']:
            assert Path(v['path']).parent==OUT/'final' and sha(v['path'])==v['sha256']
            old=next(x for x in before['renders'] if x['view']==v['view'])
            assert all(v[k]==old[k] for k in ('camera_xyz','target_xyz','lens_mm'))
            with Image.open(v['path']) as im:
                im.load();assert im.size==((576,1024) if v['view']=='hero_vertical' else (1200,760))
            viewed.append({'path':v['path'],'sha256':v['sha256'],'model_sha256':row['model_sha256']})
    return manifest,protected,boards,snapshot,viewed

def publish():
    target=OUT/'final-review-15.json';assert not target.exists(),'Immutable review15 already published'
    manifest,protected,boards,snapshot,viewed=verify()
    sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for row in manifest['records']:
        a=Audit(Path(row['model']));r=a.run();assert not r['errors'] and a.stats['degenerate_triangles']==0
        basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':row['variant'],'sha256':row['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'tangents':basis,'warnings':r['warnings']})
    pending=[]
    for row in manifest['records']:
        canonical=ROOT/'assets/environment_3d/soviet_housing'/Path(row['model']).name
        old=snapshot[canonical.relative_to(ROOT).as_posix()];assert sha(canonical)==old['sha256'],'Canonical drift'
        temp=canonical.with_suffix('.review15.tmp');assert not temp.exists()
        temp.write_bytes(Path(row['model']).read_bytes());assert sha(temp)==row['model_sha256']
        pending.append((row,canonical,temp,Path(old['snapshot'])))
    done=[]
    try:
        for row,canonical,temp,old in pending:
            os.replace(temp,canonical);done.append((canonical,old));assert sha(canonical)==row['model_sha256']
            row['candidate']=row['model'];row['model']=str(canonical)
        report={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'bounded internal-window-return finish refinement published; goal incomplete; aesthetic acceptance pending','records':manifest['records'],'metrics':metrics,'tests_passed':17,'render_count':len(viewed),'pixel_review':{'reviewer':'parent inspected exact final four PNGs and five boards','renders':viewed,'scope':'Internal central window soffits/jambs smoother than the inherited coarse aggregate; same geometry/camera/light, not removal of real shadow.'},'boards':boards,'protected_models':protected,'baseline14_files_verified':len(snapshot),'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in Path(__file__).parent.glob('*.py')},'test_log_sha256':sha(OUT/'test-final.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'determinism_sha256':sha(OUT/'determinism-final15.json'),'changes':['Only existing internal central soffit/jamb faces reassigned from exposed_aggregate_facade to smooth mineral material.','All old materials and30image payloads unchanged, including white frames14 and glass12.','All exported triangle corner attributes match review14 exactly after remapping the new return group to the old wall group; grouping/indices differ.'],'limits':['Smooth mineral factors are artistic estimates, not measured material identity; hidden pier face extensions remain inherited, no emission.','Glass/frames configuration, wall patina, balcony configuration, entrance proportions and perspective still differ.','Only entrada and hero_vertical rerendered per condition this revision (four images), not10fresh views.','No Godot import/runtime, aesthetic approval, optimization, complete collision validation or interiors.','Central STOP preserved; regression not rerun or declared GREEN.']}
        target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    except BaseException:
        for canonical,old in reversed(done):canonical.write_bytes(old.read_bytes());assert sha(canonical)==sha(old)
        raise
    print(json.dumps({'published':str(target),'tests':17,'renders':len(viewed),'metrics':[{k:r[k] for k in ('variant','sha256','triangles','meshes','images','bytes')} for r in metrics]},indent=2))

if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        data,protected,boards,snapshot,viewed=verify();print(json.dumps({'models':len(data['records']),'protected':len(protected),'boards':len(boards),'snapshot':len(snapshot),'renders':len(viewed)},indent=2))
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--verify or --publish after pixel inspection')
