"""Final hash reconciliation and recorded inspection of the exact four PNGs.

No publication, shared documentation, engine integration or aesthetic approval.
"""
import json,struct,subprocess,sys
from pathlib import Path
from collections import Counter
from PIL import Image
from geometry_complete import guard,safe_file,sha,ROOT,OUT,recipe_hashes
VIEWS={'whole','opposite','top','detail'}
OBSERVATIONS={
    'whole':'Exact final pixels inspected: full assembly inside frame with margin; two mineral panels and center seam readable; all 16 muted sage/ochre/slate faceted holds visible; both feet, posts and right rear brace readable. No clipped assembly, black crush or apparent hold crossing the panel seam.',
    'opposite':'Exact final pixels inspected: complete rear assembly inside frame; two rails, both braces and both feet visible; brace-to-post and brace-to-foot terminals legible with neutral fill. Rear open regions remain visibly empty.',
    'top':'Exact final pixels inspected: complete foot depth, post tops, panel thickness/center seam and projecting holds inside frame. Flat overhead orientation intentional; no clipped foot ends or washed-out silhouette.',
    'detail':'Exact final pixels inspected: intentional close crop centered on right rear brace, complete right foot and lower post; both brace terminals and post-foot interface remain visible. Unrelated upper frame and opposite side intentionally cropped. Steel shading remains readable.'}

def check_geometry(g):
    expected=Counter(post_foot=2,brace_foot=2,brace_post=2,rail_post_end=4,panel_rail_strip=4,hold_panel_full_back=16)
    assert g['passed'] and not g['errors'] and g['mesh_count']==26 and g['triangle_count']==312
    assert g['convex_count']==26 and not g['invalid_shapes'] and g['distinct_component_pairs_reconciled']==325
    assert g['inventory']==dict(passed=True,missing=[],extra=[])
    assert not g['positive_volume_intersections'] and not g['same_facing_exterior_coplanars']
    assert Counter(j['kind'] for j in g['interfaces'])==expected
    assert all(j['passed'] and abs(j['signed_gap_m'])<=2e-5 and abs(j['covered_area_m2']-j['target_area_m2'])<=j['area_budget_m2'] for j in g['interfaces'])
    ids=lambda rows:{(j['kind'],j['part'],j['support']) for j in rows}
    assert len(ids(g['interfaces']))==30 and ids(g['interfaces'])==ids(g['interface_negative_controls'])
    for nc in g['interface_negative_controls']:
        required={'removed_support','separated_2mm','buried_2mm','lateral_contact_loss'}
        if nc['kind']=='panel_rail_strip':required|={'half_height_support','partial_panel_contact_loss','contact_face_triangle_removed'}
        assert nc['passed'] and set(nc['cases'])==required and all(x['rejected'] for x in nc['cases'].values())
    assert g['ground_datum']['passed'] and len(g['ground_datum']['feet'])==2
    assert len(g['ground_negative_controls'])==6 and all(g['ground_negative_controls'].values())
    assert len(g['observer_controls'])==4 and all(x['passed'] for x in g['observer_controls'])
    assert Counter(x['kind'] for x in g['finite_ray_samples'])==Counter(positive_hold=16,positive_panel=2,rear_open=9,underframe_open=6)
    assert all(x['passed'] for x in g['finite_ray_samples'])
    assert g['recipe_hashes']==recipe_hashes() and g['recipe_hashes']

def main():
    guard();model=safe_file('climb_a.glb');h=sha(model);assert sha(safe_file('climb_b.glb'))==h
    cmd=[sys.executable,'-B',str(ROOT/'ferramentas/outdoor_bouldering_wall/exported_checks.py')]
    p=subprocess.run(cmd,capture_output=True,timeout=180)
    log=safe_file('geometry-verified.log');log.write_bytes(p.stdout+p.stderr);assert p.returncode==0
    read=lambda name:json.loads(safe_file(name).read_text(encoding='utf8'))
    g=read('geometry-report.json');check_geometry(g)
    n=read('normal-report.json');assert n['pass'] and len(n['objects'])==26 and sum(o['triangles'] for o in n['objects'])==312
    assert all(o['pass'] and not o['degenerate_triangles'] and not o['bad_corner_normals'] and all(c['pass'] and c['signed_volume']>0 and not c['non_two_sided_edges'] and not c['inconsistent_edges'] for c in o['components']) for o in n['objects'])
    r=read('resource-report.json');assert r['status']=='pass' and r['meshes']==26 and r['primitives']==26 and r['tangent_audit']['passed']
    a=read('auditor-receipt.json');assert a['passed'] and a['dependency_hashes_before']==a['dependency_hashes_after'] and len(a['runs'])==2
    for path,digest in a['dependency_hashes_after'].items():assert sha(ROOT/path)==digest
    for run in a['runs']:assert run['returncode']==0 and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256']
    d=read('determinism.json');assert d['passed'] and len(d['runs'])==2 and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2] and len(d['snapshots'][0])>6
    for path,digest in d['snapshots'][2].items():assert sha(Path(path) if Path(path).is_absolute() else ROOT/path)==digest,path
    assert len({x['pid'] for x in d['runs']})==2 and d['output_sha256']==[h,h]
    for run in d['runs']:assert run['returncode']==0 and run['output_sha256']==h and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256']
    manifest=read('render-report.json');assert manifest['status']=='complete' and manifest['source_sha256']==h
    assert set(manifest['images'])==VIEWS and set(manifest['view_records'])==VIEWS
    assert manifest['resolution']==[1100,1100] and manifest['samples']==32 and manifest['imported_meshes']==26 and manifest['engine']=='BLENDER_EEVEE'
    assert manifest['script_sha256']==sha(ROOT/'ferramentas/outdoor_bouldering_wall/render.py') and manifest['claim_sha256']==sha(guard())
    # Geometry was deterministically rerun above; manifest must still match it byte-for-byte.
    for name,digest in manifest['qa_report_hashes'].items():assert sha(safe_file(name))==digest
    inspected={}
    for name in sorted(VIEWS):
        v=manifest['view_records'][name];png=safe_file(v['file']);assert v['file']==name+'.png' and v['sha256']==manifest['images'][name]==sha(png) and v['source_sha256']==h
        with Image.open(png) as im:
            im.load();assert im.size==(1100,1100) and im.format=='PNG'
        inspected[name]=dict(file=png.name,sha256=v['sha256'],source_sha256=h,inspected=True,observation=OBSERVATIONS[name])
    for report in (g,n,r,a,d):assert report['sha256']==h
    execution=read('render-execution.json');assert execution['returncode']==0 and execution['source_sha256']==h and sha(safe_file(execution['log']))==execution['log_sha256']
    raw=model.read_bytes();length=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+length])
    assert len(doc['materials'])==5 and not doc.get('images') and not doc.get('animations') and not doc.get('skins')
    base=read('protected-baseline.json');differences=[]
    for name,digest in base.items():
        path=ROOT/name;current=sha(path) if path.is_file() else None
        if current!=digest:differences.append(dict(path=name,baseline_sha256=digest,current_sha256=current))
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.is_file() and sha(stop)=='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    builder_original=OUT/'history-before-completion/build.py';assert sha(builder_original)==sha(ROOT/'ferramentas/outdoor_bouldering_wall/build.py')
    artifacts=['climb_a.glb','climb_b.glb','geometry-report.json','normal-report.json','resource-report.json','auditor-receipt.json','determinism.json','render-report.json','render-execution.json']+[v+'.png' for v in sorted(VIEWS)]
    report=dict(passed=True,sha256=h,artifact_hashes={name:sha(safe_file(name)) for name in artifacts},inspection=inspected,script_sha256=sha(Path(__file__)),geometry_execution=dict(command=cmd,returncode=p.returncode,log=log.name,log_sha256=sha(log)),counts=dict(meshes=26,triangles=312,materials=len(doc['materials']),images=len(doc.get('images',[])),interfaces=len(g['interfaces']),interface_mutation_cases=sum(len(x['cases']) for x in g['interface_negative_controls']),ground_mutation_cases=len(g['ground_negative_controls']),finite_rays=len(g['finite_ray_samples'])),world_bounds_m=g['world_bounds_m'],scope='Technical QA and four inspected offline renders complete. No publication, shared docs, viewer, Godot or regression execution. No aesthetic or structural certification.',builder_unchanged_from_handoff=True,claim_sha256=sha(guard()),stop_preserved=True,protected_baseline=dict(files_checked=len(base),differences=differences,note='Two unrelated soviet-housing GLBs differ from inherited baseline. Not modified by this task; provenance of earlier/concurrent change unknown; not restored.'),issues=['Initial render requested EEVEE_NEXT but this Mixar exposes BLENDER_EEVEE; failure/script preserved in history, corrected and all final receipts regenerated.','Mixar bundled add-ons emit SyntaxWarning/registration notices and World.use_nodes deprecation warning; final commands exit zero and no model audit errors.'])
    safe_file('completion-report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
    print(json.dumps(dict(passed=True,sha256=h,counts=report['counts'],inspected_views=sorted(inspected),protected_baseline_differences=[d['path'] for d in differences]),indent=2))
if __name__=='__main__':main()
