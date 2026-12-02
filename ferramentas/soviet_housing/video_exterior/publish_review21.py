"""Publish21 only after resource, fixed-view and exact-pixel inspection gates."""
import datetime,hashlib,json,os,re,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-21';BASE=OUT/'baseline-review20';OWNER='soviet-housing-conversation-video-exterior';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    for p in (OUT/'production-claim.json',OUT.parent/'production-claim.json'):assert json.loads(p.read_text())['owner']==OWNER
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==155
    allowed={'ferramentas/soviet_housing/video_exterior/build.py'}
    for rel,row in snapshot.items():
        assert sha(row['snapshot'])==row['sha256']
        if rel not in allowed:assert sha(ROOT/rel)==row['sha256'],rel
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for path,h in protected.items():assert sha(path)==h
    det=json.loads((OUT/'determinism-lowered21.json').read_text());assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    required={'ferramentas/soviet_housing/video_exterior/'+n for n in ('build.py','macro_fields.py','notice19.py','canopy18.py','test_fidelity21.py','capture_final21.py','render_reference21.py','boards_review21.py','determinism21.py','publish_review21.py')}
    required.update({'ferramentas/build_ak47_classic.py','ferramentas/soviet_housing/materials.py'});assert required<=det['source_hashes'].keys()
    for path,h in det['source_hashes'].items():assert sha(ROOT/path)==h,path
    for row in det['models']:assert sha(row['candidate'])==sha(row['rebuilt'])==row['sha256']
    text=(OUT/'test-lowered21.log').read_text();assert re.findall(r'Ran (\d+) tests',text)==['12'] and text.rstrip().endswith('OK')
    boards=json.loads((OUT/'boards-lowered21.json').read_text());assert len(boards['boards'])==7
    for path,h in boards['input_hashes'].items():assert sha(path)==h
    review=json.loads((OUT/'pixel-review21.json').read_text());assert review['aesthetic_user_approval'] is False
    inspected={str(Path(row['path']).resolve()):row['sha256'] for row in review['images']};expected={}
    for b in boards['boards'].values():
        assert sha(b['path'])==b['sha256'];expected[str(Path(b['path']).resolve())]=b['sha256']
        with Image.open(b['path']) as im:im.load();assert list(im.size)==b['dimensions']
    old=json.loads((BASE/'output/soviet-housing-video-exterior/review-20/final/manifest.json').read_text());oldfit=json.loads((BASE/'output/soviet-housing-video-exterior/review-20/final/manifest-reference20.json').read_text())
    regular=json.loads((OUT/'final/manifest.json').read_text());fitted=json.loads((OUT/'final/manifest-reference21.json').read_text());assert len(regular['records'])==len(fitted['records'])==2
    fit=OUT.parent/'review-16/camera-fit16-constrained.json';assert sha(fit)==fitted['camera_fit_sha256']
    assert sha(ROOT/'ferramentas/soviet_housing/video_exterior/render_reference21.py')==fitted['adapter_sha256']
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
    assert len(expected)==13 and inspected==expected
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    return regular,fitted,protected,boards,snapshot,viewed,det

def publish():
    target=OUT/'final-review-21.json';assert not target.exists(),'Immutable21 already published'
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
        temp=canonical.with_suffix('.review21.tmp');assert not temp.exists();temp.write_bytes(Path(row['model']).read_bytes());assert sha(temp)==row['model_sha256'];pending.append((row,canonical,temp,Path(old['snapshot'])))
    done=[]
    try:
        for row,canonical,temp,old in pending:
            os.replace(temp,canonical);done.append((canonical,old));assert sha(canonical)==row['model_sha256'];row['candidate']=row['model'];row['model']=str(canonical)
        result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'primary facade painted band height refinement published; goal incomplete, aesthetic acceptance pending','records':manifest['records'],'reference_camera_records':fitted['records'],'metrics':metrics,'tests_passed':12,'render_count':len(viewed),'boards':boards['boards'],'pixel_review':json.loads((OUT/'pixel-review21.json').read_text()),'protected_models':protected,'baseline20_files_verified':len(snapshot),'source_hashes':det['source_hashes'],'test_log_sha256':sha(OUT/'test-corrected21.log'),'manifest_sha256':sha(OUT/'final/manifest.json'),'fitted_manifest_sha256':sha(OUT/'final/manifest-reference21.json'),'determinism_sha256':sha(OUT/'determinism-final21.json'), 'changes':['Existing primary plinth fronts raised to artistic2.30, narrow top border added with existing material; entrance/window apertures retained.','Opening-aware continuation on neighboring bay9/13 piers and below sill removes initial abrupt cutoff; scope supplement preserved.','All30image payloads/material properties identical20; changed triangle attributes bounded to front paint bandX0..15,Y.55..2.32.','Underlying wall/roof/entrance19/canopy18/panel17/foundation and other architecture retained.'], 'limits':['Artistic image-led paint boundary, not measured floor level, structural modification or literal physical wall thickness.','Continuation on neighboring window piers is an inferred treatment; outside study region previous low paint band remains.','Band color remains inherited20; hue/weathering/reference context still differ.','Six new renders and seven boards, fixed cameras/light; camera16 approximate.','No user appearance approval, Godot/runtime, full collisions, optimization, interiors or gameplay integration.','Central STOP preserved; regression runner not started or GREEN claimed.']}
        result['test_log_sha256']=sha(OUT/'test-lowered21.log')
        result['determinism_sha256']=sha(OUT/'determinism-lowered21.json')
        result['changes']=[s.replace('artistic2.30','artistic1.85').replace('Y.55..2.32','Y.55..1.87') for s in result['changes']]
        result['limits'].append('Earlier2.30-height candidate and images archived as overhigh; final artistic height1.85 is still approximate, not measured.')
        target.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    except BaseException:
        for canonical,old in reversed(done):canonical.write_bytes(old.read_bytes());assert sha(canonical)==sha(old)
        raise
    print(json.dumps({'published':str(target),'tests':12,'renders':len(viewed),'metrics':metrics},indent=2))
if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        a,b,c,d,e,f,g=verify();print('VERIFY21_OK',len(a['records']),len(c),len(d['boards']),len(e),len(f))
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--verify or --publish after exact-pixel inspection')
