"""Verify the exact canonical court and its existing production evidence."""
from pathlib import Path
import hashlib,importlib.util,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/neighborhood-basketball-court'
MODEL=ROOT/'assets/environment_3d/neighborhood_basketball_court/quadra_basquete.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    assert claim['asset_id']=='neighborhood_basketball_court' and claim['owner']=='hospital-corridors-doors-roadside-sequence' and claim['status'] in ('reserved','delivered')
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));h=sha(MODEL);assert meta['sha256']==h
    assert all(sha(OUT/f'run{i}/court-corrected.glb')==h for i in (3,4,5))
    spec=importlib.util.spec_from_file_location('court_final_audit',ROOT/'ferramentas/roadside_return_point/audit.py');auditmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditmod)
    audit=auditmod.RoadAudit(MODEL).run();assert audit['status']=='PASS' and not audit['warnings'] and not audit['errors']
    assert sum(x['triangles'] for x in audit['primitives'])==meta['triangles'] and len(audit['primitives'])==meta['meshes'] and len(audit['images'])==meta['embedded_images']
    for row in meta['sources']:assert sha(ROOT/row['path'])==row['sha256']
    geom=json.loads((OUT/'geometric-report.json').read_text());assert geom['model_sha256']==h and geom['passed'] and all(x['passed'] for x in geom['checks'])
    render=json.loads((OUT/'render-manifest.json').read_text());assert render['model_sha256']==h and sha(HERE/'render.py')==render['script_sha256']
    assert len(render['images'])==4 and {x['view'] for x in render['images']}=={'overview','opposite','elevated','hoop-closeup'}
    for row in render['images']:
        path=Path(row['path']);assert sha(path)==row['sha256'];im=Image.open(path);im.load()
    board=OUT/'contact-sheet.png';image=Image.open(board);image.load()
    browser=json.loads((OUT/'viewer/browser-validation.json').read_text());assert browser['sha256']==h and browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert {x['mode'] for x in browser['results']}=={'close','crash','unchanged-reopen'}
    for row in browser['results']:assert row['sha256']==h and row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'] and row['launcher_exit']==0
    baseline=json.loads((ROOT/'output/neighborhood-basketball-court-parent/baseline.json').read_text())
    changes=[{'path':p,'before':expected,'current':sha(ROOT/p) if (ROOT/p).is_file() else None} for p,expected in baseline.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=expected]
    critical=[x for x in changes if x['path']=='project.godot' or x['path'].startswith(('scripts/','scenes/'))]
    assert not critical,critical
    spec=importlib.util.spec_from_file_location('court_final_viewer',HERE/'review.py');review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review);page,runtime,model,_=review.prepare();assert model==MODEL
    report={'status':'PASS: resource, sampled geometry, render, real launcher and preservation checks','sha256':h,'model':MODEL.relative_to(ROOT).as_posix(),'unique_designs':1,'static_states':1,'meshes':meta['meshes'],'triangles':meta['triangles'],'embedded_images':meta['embedded_images'],'dimensions_y_up_m':meta['dimensions_y_up_m'],'geometry_checks':len(geom['checks']),'render_views':4,'contact_sheet':board.relative_to(ROOT).as_posix(),'contact_sheet_sha256':sha(board),'viewer_bytes':{'entry_html':len(page),'asset_specific_runtime':len(runtime),'shared_vendor':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'original_glb':MODEL.stat().st_size},'baseline':{'total':len(baseline),'unchanged':len(baseline)-len(changes),'changes':changes},'central_stop_present':Path('C:/Projects/regression-automation/state/STOP').exists(),'limits':['One static environmental court, artistic dimensions not homologated; nets omitted','Simple uniform materials, faceted tubular metal; not approved realism','Geometry tests are finite support/clearance samples, not physics/navigation/structural certification','Godot/regression not executed because central STOP is preserved','Collision, LODs, gameplay/sport integration, main catalog republication and human aesthetic acceptance pending']}
    (OUT/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
