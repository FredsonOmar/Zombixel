"""Final readback per unit; no rebuild, engine run or foreign-file changes."""
from pathlib import Path
import json,sys
from PIL import Image
from geometry import collect,ROOT,sha
from build_checked import claim_for


def verify(asset):
    claim=claim_for(asset);out=ROOT/claim['output_namespace'];tools=ROOT/claim['source_namespace'];model=ROOT/claim['asset_namespace']/claim['filename'];meta=json.loads(model.with_suffix('.asset.json').read_text(encoding='utf8'));h=sha(model);assert h==meta['sha256'];objects,audit=collect(model);assert len(objects)==meta['meshes'] and sum(len(t) for t in objects.values())==meta['triangles']
    geometry=json.loads((out/'geometry-final.json').read_text());assert geometry['passed'] and geometry['sha256']==h and all(geometry['checks'].values()) and all(geometry['negative_controls_detected'].values())
    production=json.loads((ferramentas/'production.json').read_text(encoding='utf8'));assert production['sha256']==h and production['source_sha256']==sha(ferramentas/'build.py') and production['geometry_script_sha256']==sha(ferramentas/'test_geometry.py') and production['geometry_observer_sha256']==sha(Path(__file__).parent/'geometry.py')
    for run in production['run_pair']:assert sha(out/run/(Path(claim['filename']).stem+'_corrected.glb'))==h
    render=json.loads((out/'final-renders/render-manifest.json').read_text());assert render['model_sha256']==h and render['script_sha256']==sha(Path(__file__).parent/'render.py')
    assert len(render['images'])==4 and {x['view'] for x in render['images']}=={'overview','opposite','elevated','detail'}
    for row in render['images']:
        p=Path(row['path']);assert sha(p)==row['sha256'];im=Image.open(p);im.load()
    Image.open(out/'final-renders/prancha.png').load()
    browser=json.loads((out/'viewer/browser-validation.json').read_text());assert browser['sha256']==h and browser['meshes']==meta['meshes'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert len(browser['results'])==3 and {x['mode'] for x in browser['results']}=={'close','crash','unchanged-reopen'}
    for x in browser['results']:assert x['sha256']==h and x['browser_closed'] and x['supervisor_closed'] and x['listener_closed'] and x['launcher_exit']==0
    baseline=json.loads((ROOT/'output/court-followon-sequence/protected-baseline.json').read_text());changed=[{'path':p,'before':value,'current':sha(ROOT/p) if (ROOT/p).is_file() else None} for p,value in baseline.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=value]
    critical=[r for r in changed if r['path']=='project.godot' or r['path'].startswith(('scripts/','scenes/','docs/context/'))];assert not critical,critical
    report={'asset_id':asset,'status':'PASS: offline visual resource and real launcher acceptance; not engine or human acceptance','sha256':h,'model':model.relative_to(ROOT).as_posix(),'meshes':meta['meshes'],'triangles':meta['triangles'],'dimensions_y_up_m':meta['dimensions_y_up_m'],'embedded_images':meta['embedded_images'],'geometry_check_groups':len(geometry['checks']),'negative_controls':len(geometry['negative_controls_detected']),'render_views':4,'viewer':{'entry_html_bytes':(out/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'original_model_bytes':model.stat().st_size,'loopback_closed_all_runs':True},'baseline':{'total':len(baseline),'unchanged':len(baseline)-len(changed),'changes':changed},'central_stop_present':Path('C:/Projects/regression-automation/state/STOP').exists(),'limits':meta['limitations'],'aesthetic_approval':'pending','engine_import_gameplay_collision_lod_integration':'pending; not executed, STOP preserved'}
    (out/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');production['status']='delivered_for_evaluation';production['pending']=['human aesthetics','Godot, collision, LOD, gameplay integration'];production['delivery_report']=(out/'delivery.json').relative_to(ROOT).as_posix();(ferramentas/'production.json').write_text(json.dumps(production,ensure_ascii=False,indent=2),encoding='utf8')
    claim['status']='delivered';claim['delivery_model']=report['model'];claim['delivery_sha256']=h;(ferramentas/'ownership.json').write_text(json.dumps(claim,ensure_ascii=False,indent=2),encoding='utf8');assert json.loads((ferramentas/'ownership.json').read_text(encoding='utf8'))['delivery_sha256']==sha(model)
    print(json.dumps(report,ensure_ascii=False));return report

if __name__=='__main__':verify(sys.argv[1])
