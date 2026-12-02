"""Publish20 only after resource, fixed-view and exact-pixel inspection gates."""
import datetime,hashlib,json,os,re,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-20';BASE=OUT/'baseline-review19';OWNER='soviet-housing-conversation-video-exterior';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    for p in (OUT/'production-claim.json',OUT.parent/'production-claim.json'):assert json.loads(p.read_text())['owner']==OWNER
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==148
    allowed={'ferramentas/soviet_housing/video_exterior/build.py','ferramentas/soviet_housing/video_exterior/finishes.py'}
    for rel,row in snapshot.items():
        assert sha(row['snapshot'])==row['sha256']
        if rel not in allowed:assert sha(ROOT/rel)==row['sha256'],rel
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for path,h in protected.items():assert sha(path)==h
    det=json.loads((OUT/'determinism-final20.json').read_text());assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    required={'ferramentas/soviet_housing/video_exterior/'+n for n in ('build.py','macro_fields.py','notice19.py','canopy18.py','finishes.py','test_fidelity20.py','capture_final20.py','render_reference20.py','boards_review20.py','determinism20.py','publish_review20.py')}
    required.update({'ferramentas/build_ak47_classic.py','ferramentas/soviet_housing/materials.py'});assert required<=det['source_hashes'].keys()
    for path,h in det['source_hashes'].items():assert sha(ROOT/path)==h,path
    for row in det['models']:assert sha(row['candidate'])==sha(row['rebuilt'])==row['sha256']
    text=(OUT/'test-final.log').read_text();assert re.findall(r'Ran (\d+) tests',text)==['13'] and text.rstrip().endswith('OK')
    boards=json.loads((OUT/'boards20.json').read_text());assert len(boards['boards'])==8
    for path,h in boards['input_hashes'].items():assert sha(path)==h
    review=json.loads((OUT/'pixel-review20.json').read_text());assert review['aesthetic_user_approval'] is False
    inspected={str(Path(row['path']).resolve()):row['sha256'] for row in review['images']};expected={}
    for b in boards['boards'].values():
        assert sha(b['path'])==b['sha256'];expected[str(Path(b['path']).resolve())]=b['sha256']
        with Image.open(b['path']) as im:im.load();assert list(im.size)==b['dimensions']
    old=json.loads((BASE/'output/soviet-housing-video-exterior/review-19/final/manifest.json').read_text());oldfit=json.loads((BASE/'output/soviet-housing-video-exterior/review-19/final/manifest-reference19.json').read_text())
    regular=json.loads((OUT/'final/manifest.json').read_text());fitted=json.loads((OUT/'final/manifest-reference20.json').read_text());assert len(regular['records'])==len(fitted['records'])==2
    fit=OUT.parent/'review-16/camera-fit16-constrained.json';assert sha(fit)==fitted['camera_fit_sha256']
    assert sha(ROOT/'ferramentas/soviet_housing/video_exterior/render_reference20.py')==fitted['adapter_sha256']
    viewed=[]
    for row in regular['records']:
        model=OUT/'candidate'/Path(row['model']).name;assert Path(row['model'])==model;assert sha(model)==row['model_sha256']
        prior=next(r for r in old['records'] if r['variant']==row['variant']);afterfit=next(r for r in fitted['records'] if r['variant']==row['variant']);priorfit=next(r for r in oldfit['records'] if r['variant']==row['variant'])
        assert afterfit['model_sha256']==row['model_sha256'] and afterfit['model']==row['model'];assert {v['view'] for v in row['renders']}=={'entrada','hero_vertical'} and len(row['renders'])==2
        for v in row['renders']:
            pv=next(p for p in prior['renders'] if p['view']==v['view']);assert all(v[k]==pv[k] for k in ('camera_xyz','target_xyz','lens_mm'))
        assert len(afterfit['renders'])==1;v=afterfit['renders'][0];pv=priorfit['renders'][0];assert all(v[k]==pv[k] for k in ('camera_xyz','camera_right','camera_up','target_xyz','lens_mm','sensor_fit','sensor_width_mm'))
        assert afterfit['projection']['analytic_native_max_abs_error_pixels']<.002
        for v in row['renders']+afterfit['renders']:
            assert Path(v['path']).parent==OUT/'final' and sha(v['path'])==v['sha256'];expected[str(Path(v['path']).resolve())]=v['sha256']
            with Image.open(v['path']) as im:im.load();assert im.size==((1200,760) if v['view']=='entrada' else (576,1024))
            viewed.append({'path':v['path'],'sha256':v['sha256'],'model_sha256':row['model_sha256']})
    assert len(expected)==14 and inspected==expected
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    return regular,fitted,protected,boards,snapshot,viewed,det

def publish():
    target=OUT/'final-review-20.json';assert not target.exists(),'Immutable20 already published'
    manifest,fitted,protected,boards,snapshot,viewed,det=verify();sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[]
    for row in manifest['records']:
        a=Audit(Path(row['model']));r=a.run();assert not r['errors'] and a.stats['degenerate_triangles']==0;basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':row['variant'],'sha256':row['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':a.path.stat().st_size,'tangents':basis,'warnings':r['warnings']})
    pending=[]
    for row in manifest['records']:
        canonical=ROOT/'assets/environment_3d/soviet_housing'/Path(row['model']).name;old=snapshot[canonical.relative_to(ROOT).as_posix()];assert sha(canonical)==old['sha256'],'Canonical drift'
        temp=canonical.with_suffix('.review20.tmp');assert not temp.exists();temp.write_bytes(Path(row['model']).read_bytes());assert sha(temp)==row['model_sha256'];pending.append((row,canonical,temp,Path(old['snapshot'])))
    done=[]
    try:
        for row,canonical,temp,old in pending:
            os.replace(temp,canonical);done.append((canonical,old));assert sha(canonical)==row['model_sha256'];row['candidate']=row['model'];row['model']=str(canonical)
        result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'coarser facade aggregate color/normal refinement published; goal incomplete, aesthetic acceptance pending','records':manifest['records'],'reference_camera_records':fitted['records'],'metrics':metrics,'tests_passed':13,'render_count':len(viewed),'boards':boards['boards'],'pixel_review':json.loads((OUT/'pixel-review20.json').read_text()),'protected_models':protected,'baseline19_files_verified':len(snapshot),'source_hashes':det['source_hashes'],'test_log_sha256':sha(OUT/'test-final.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'fitted_manifest_sha256':sha(OUT/'final/manifest-reference20.json'),'determinism_sha256':sha(OUT/'determinism-final20.json'), 'changes':['Only procedural facade grain distribution coarsened; same palette, UV scale, height amplitude and roughness recipe.','All geometry accessor payloads, indices, UVs/tangents, nodes/transforms and material render properties identical19.','Three of30image payloads changed: generated base albedo0, consumed normal3 and consumed facade atlas4;27others byte-identical.','Entrance19, canopy18 and panel patina17 retained; seam/patch composition recipe retained but atlas pixels incorporate new grain.'], 'limits':['Cosmetic OpenGL normal relief, not physical displacement or measured real aggregate size.','Color palette values preserved, not image histogram or perceived brightness equivalence; density/coverage changed.','Facade remains uniform/regular relative to real weathered panels; glass, joints, balconies, entrance/context differ.','Six fresh renders and eight boards; fixed cameras/light, approximate16 camera not physical calibration.','No aesthetic approval, Godot/runtime, optimization, full collisions, interiors or gameplay integration.','Central STOP retained; no regression runner launched or GREEN claim.']}
        target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    except BaseException:
        for canonical,old in reversed(done):canonical.write_bytes(old.read_bytes());assert sha(canonical)==sha(old)
        raise
    print(json.dumps({'published':str(target),'tests':13,'renders':len(viewed),'metrics':metrics},indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        a,b,c,d,e,f,g=verify();print('VERIFY20_OK',len(a['records']),len(c),len(d['boards']),len(e),len(f))
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--verify or --publish after exact-pixel inspection')
