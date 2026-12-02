"""Publish51 only after resource, fixed-view and exact-pixel inspection gates."""
import datetime,hashlib,json,os,re,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-51';BASE=OUT/'baseline-review50';OWNER='soviet-housing-conversation-video-exterior';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    for p in (OUT/'production-claim.json',OUT.parent/'production-claim.json'):assert json.loads(p.read_text())['owner']==OWNER
    snapshot=json.loads((BASE/'snapshot.json').read_text());assert len(snapshot)==372
    allowed={'ferramentas/soviet_housing/video_exterior/build.py'}
    for rel,row in snapshot.items():
        assert sha(row['snapshot'])==row['sha256']
        if rel not in allowed:assert sha(ROOT/rel)==row['sha256'],rel
    protected=json.loads((OUT.parent/'protected-before.json').read_text());assert len(protected)==14
    for path,h in protected.items():assert sha(path)==h
    det=json.loads((OUT/'determinism-final51.json').read_text());assert det['identical'] and det['fresh_process'] and det['exit_code']==0
    required={'ferramentas/soviet_housing/video_exterior/'+n for n in ('build.py','canopy_fit50.py','finishes.py','facade_contrast30.py','joint_finish32.py','head_repair34.py','low_balcony35.py','balcony_paint36.py','balcony_depth38.py','balcony_spacing39.py','balcony_rhythm40.py','balcony_spacing41.py','macro_fields.py','notice19.py','canopy18.py','plinth_finish22.py','plinth_finish24.py','entry_finish25.py','test_fidelity51.py','capture_final51.py','render_reference51.py','boards_review51.py','determinism51.py','publish_review51.py')}
    required.update({'ferramentas/build_ak47_classic.py','ferramentas/soviet_housing/materials.py'});assert required<=det['source_hashes'].keys()
    for path,h in det['source_hashes'].items():assert sha(ROOT/path)==h,path
    for row in det['models']:assert sha(row['candidate'])==sha(row['rebuilt'])==row['sha256']
    text=(OUT/'test-unlit-final51.log').read_text();assert re.findall(r'Ran (\d+) tests',text)==['12'] and text.rstrip().endswith('OK')
    boards=json.loads((OUT/'boards-final51.json').read_text());assert len(boards['boards'])==7
    for path,h in boards['input_hashes'].items():assert sha(path)==h
    review=json.loads((OUT/'pixel-review51.json').read_text());assert review['aesthetic_user_approval'] is False
    inspected={str(Path(row['path']).resolve()):row['sha256'] for row in review['images']};expected={}
    for b in boards['boards'].values():
        assert sha(b['path'])==b['sha256'];expected[str(Path(b['path']).resolve())]=b['sha256']
        with Image.open(b['path']) as im:im.load();assert list(im.size)==b['dimensions']
    old=json.loads((BASE/'output/soviet-housing-video-exterior/review-50/final-corrected/manifest.json').read_text());oldfit=json.loads((BASE/'output/soviet-housing-video-exterior/review-50/final-corrected/manifest-reference50.json').read_text())
    regular=json.loads((OUT/'final-unlit/manifest.json').read_text());fitted=json.loads((OUT/'final-unlit/manifest-reference51.json').read_text());assert len(regular['records'])==len(fitted['records'])==2
    fit=OUT.parent/'review-16/camera-fit16-constrained.json';assert sha(fit)==fitted['camera_fit_sha256']
    assert sha(ROOT/'ferramentas/soviet_housing/video_exterior/render_reference51.py')==fitted['adapter_sha256']
    viewed=[]
    for row in regular['records']:
        model=OUT/'candidate-final'/Path(row['model']).name;assert Path(row['model'])==model;assert sha(model)==row['model_sha256']
        prior=next(r for r in old['records'] if r['variant']==row['variant']);afterfit=next(r for r in fitted['records'] if r['variant']==row['variant']);priorfit=next(r for r in oldfit['records'] if r['variant']==row['variant'])
        assert afterfit['model_sha256']==row['model_sha256'] and afterfit['model']==row['model'];assert {v['view'] for v in row['renders']}=={'entrada','hero_vertical'} and len(row['renders'])==2
        for v in row['renders']:
            pv=next(p for p in prior['renders'] if p['view']==v['view']);assert all(v[k]==pv[k] for k in ('camera_xyz','target_xyz','lens_mm'))
        assert len(afterfit['renders'])==1;v=afterfit['renders'][0];pv=priorfit['renders'][0];assert all(v[k]==pv[k] for k in ('camera_xyz','camera_right','camera_up','target_xyz','lens_mm','sensor_fit','sensor_width_mm'))
        assert afterfit['projection']['analytic_native_max_abs_error_pixels']<.002
        for v in row['renders']+afterfit['renders']:
            assert Path(v['path']).parent==OUT/'final-unlit' and sha(v['path'])==v['sha256'];expected[str(Path(v['path']).resolve())]=v['sha256']
            with Image.open(v['path']) as im:im.load();assert im.size==((1200,760) if v['view']=='entrada' else (576,1024))
            viewed.append({'path':v['path'],'sha256':v['sha256'],'model_sha256':row['model_sha256']})
    assert len(expected)==13 and inspected==expected
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    return regular,fitted,protected,boards,snapshot,viewed,det

def publish():
    import copy
    target=OUT/'final-review-51.json';metadata_temp=OUT/'publication51.json.tmp'
    assert not target.exists() and not metadata_temp.exists(),'Immutable51 publication target exists'
    manifest,fitted,protected,boards,snapshot,viewed,det=verify()
    sys.path[:0]=[str(ROOT/'ferramentas/soviet_housing'),str(ROOT/'ferramentas/structure_completion_batch')]
    from validate import Audit
    from tangent_check import audit_tangent_basis
    metrics=[];records=copy.deepcopy(manifest['records']);pending=[]
    for row in records:
        candidate=Path(row['model']);a=Audit(candidate);r=a.run()
        assert not r['errors'] and a.stats['degenerate_triangles']==0
        basis=audit_tangent_basis(a);assert basis['passed']
        metrics.append({'variant':row['variant'],'sha256':row['model_sha256'],'triangles':a.stats['triangles'],'meshes':len(a.doc['meshes']),'images':len(a.doc['images']),'bytes':candidate.stat().st_size,'tangents':basis,'warnings':r['warnings']})
        canonical=ROOT/'assets/environment_3d/soviet_housing'/candidate.name
        old=snapshot[canonical.relative_to(ROOT).as_posix()];assert sha(canonical)==old['sha256'],'Canonical drift'
        temporary=canonical.with_suffix('.review51.tmp');assert not temporary.exists()
        pending.append((candidate,canonical,temporary,Path(old['snapshot']),old['sha256'],row['model_sha256']))
        row['candidate']=str(candidate);row['model']=str(canonical)
    result={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'primary fixture mounted with muted unlit local finish; goal incomplete, aesthetic acceptance pending','records':records,'reference_camera_records':fitted['records'],'metrics':metrics,'tests_passed':12,'render_count':len(viewed),'boards':boards['boards'],'pixel_review':json.loads((OUT/'pixel-review51.json').read_text()),'protected_models':protected,'baseline50_files_verified':len(snapshot),'source_hashes':det['source_hashes'],'test_log_sha256':sha(OUT/'test-unlit-final51.log'),'manifest_sha256':sha(OUT/'final-unlit/manifest.json'),'fitted_manifest_sha256':sha(OUT/'final-unlit/manifest-reference51.json'),'determinism_sha256':sha(OUT/'determinism-final51.json'),'scope_correction_sha256':sha(OUT/'scope-correction51.json'),'changes':['Primaryfixturebase/diffuserfollow50undersideslope; nominaldiffuser+.001closespreviousgap; baseoriginal.0025roofpenetrationretained.','2components/56trianglecornerrecordsreplacedby56percondition, afternewrole normalization. Othergeometry/attributes exact50.','Alloldmaterialdefinitions32images exact50, one addedanalyticalmutedunlitmaterialonlyon28primarydiffusertriangles; otherentranceemissionunchanged.'],'limits':['Artisticmountandfinish hypothesis, not identificationofrealfixture/structure/electrics.','Referencebrightband/facade/patina/glass/contextstilldifferent; goal incomplete.','Noaestheticapproval/Godot/runtime/integration/interiors/collisioncomplete/catalogrevalidation. STOPcentral preserved.']}
    metadata=json.dumps(result,indent=2,ensure_ascii=False)
    done=[]
    try:
        with metadata_temp.open('x',encoding='utf-8') as f:f.write(metadata)
        for candidate,canonical,temporary,old,oldhash,newhash in pending:
            assert sha(canonical)==oldhash and sha(candidate)==newhash
            with temporary.open('xb') as f:f.write(candidate.read_bytes())
            assert sha(temporary)==newhash
        for candidate,canonical,temporary,old,oldhash,newhash in pending:
            assert sha(canonical)==oldhash
            os.replace(temporary,canonical);done.append((canonical,old));assert sha(canonical)==newhash
        os.replace(metadata_temp,target)
    except BaseException:
        for canonical,old in reversed(done):canonical.write_bytes(old.read_bytes());assert sha(canonical)==sha(old)
        raise
    print(json.dumps({'published':str(target),'tests':12,'renders':len(viewed),'metrics':metrics},indent=2))

if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        a,b,c,d,e,f,g=verify();print('VERIFY51_OK',len(a['records']),len(c),len(d['boards']),len(e),len(f))
    elif sys.argv[1:]==['--publish']:publish()
    else:raise SystemExit('--verify or --publish after exact-pixel inspection')

