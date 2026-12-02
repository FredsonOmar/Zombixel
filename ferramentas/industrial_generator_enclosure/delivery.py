"""Publish/verify only the claimed generator, with current-hash evidence gates."""
from pathlib import Path
import sys,json,os,subprocess,itertools
from PIL import Image,ImageDraw,ImageFont
from build_checked import ROOT,HERE,OUT,claim,load,sha
GEOMETRY=ROOT/'ferramentas/court_followon_sequence/geometry.py'
MODEL=ROOT/'assets/environment_3d/industrial_generator_enclosure/gerador_carenado.glb'


def recipe_checks():
    recipes=[json.loads((OUT/run/'recipe.json').read_text()) for run in ('run2','run3')]
    assert recipes[0]==recipes[1]
    checks={'builder_sha256':HERE/'build.py','pipeline_sha256':HERE/'build_checked.py','tangent_helper_sha256':ROOT/'ferramentas/roadside_return_point/tangent_correction.py','audit_helper_sha256':ROOT/'ferramentas/roadside_return_point/audit.py','geometry_observer_sha256':GEOMETRY,'geometry_script_sha256':HERE/'test_geometry.py'}
    for key,path in checks.items():assert recipes[0][key]==sha(path),(key,path)
    for run in ('run2','run3'):assert sha(OUT/run/'gerador_carenado_corrected.glb')==recipes[0]['sha256']
    return recipes[0]


def evidence(model):
    recipe=recipe_checks();h=sha(model);assert recipe['sha256']==h
    observer=load('rack_triangles',GEOMETRY);objects,audit=observer.collect(model)
    geometryfile=OUT/'geometry-current.json';subprocess.run([sys.executable,'-B',str(HERE/'test_geometry.py'),str(model),str(geometryfile)],cwd=ROOT,check=True,timeout=120)
    geometry=json.loads(geometryfile.read_text());assert geometry['passed'] and geometry['sha256']==h and all(geometry['checks'].values()) and all(geometry['negative_controls_detected'].values())
    render=json.loads((OUT/'final-renders/render-manifest.json').read_text());assert render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py') and render['template_sha256']==sha(ROOT/render['template_path'])
    assert len(render['images'])==4 and {r['view'] for r in render['images']}=={'overview','opposite','elevated','detail'}
    for row in render['images']:
        path=Path(row['path']);assert sha(path)==row['sha256'];image=Image.open(path);image.load()
    return objects,audit,geometry,render


def publish():
    owner=claim();candidate=OUT/'run2/gerador_carenado_corrected.glb';objects,audit,geometry,render=evidence(candidate);h=sha(candidate)
    import numpy as np
    points=np.concatenate(list(objects.values())).reshape(-1,3);bounds=(points.max(axis=0)-points.min(axis=0)).tolist()
    metadata={'asset_id':owner['asset_id'],'label':owner['label'],'sha256':h,'meshes':len(objects),'triangles':sum(len(v) for v in objects.values()),'dimensions_y_up_m':bounds,'embedded_images':len(audit['images']),'sources':[],'method':'Original local Mixar/bpy script; analytical coated steel PBR factors, no images/scans/external service','scope':owner['scope'],'aesthetic_approval':'pending','engine_integration':'pending; STOP preserved','limitations':['Uniform analytical finishes and simple sharp-edged profiles; not photorealism approved','One static cosmetic generator housing, not electrical/mechanical/safety/engineering certification','Godot, collision, LOD, animation, power generation and gameplay integration not executed']}
    # No replacing another delivered revision. Canonical and metadata writes are individual, not crash-transactional.
    claim();MODEL.parent.mkdir(parents=True,exist_ok=True)
    if MODEL.exists():assert sha(MODEL)==h
    else:
        temp=MODEL.with_suffix('.candidate.glb');temp.write_bytes(candidate.read_bytes());assert sha(temp)==h;os.replace(temp,MODEL)
    sidecar=MODEL.with_suffix('.asset.json');temp=sidecar.with_suffix('.candidate.json');temp.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf8');os.replace(temp,sidecar);assert json.loads(sidecar.read_text(encoding='utf8'))['sha256']==sha(MODEL)
    board=Image.new('RGB',(1400,1160),'white');draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
    labels={'overview':'Visão geral','opposite':'Lado oposto','elevated':'Vista elevada','detail':'Detalhe da grelha recuada'}
    for i,row in enumerate(render['images']):
        image=Image.open(row['path']);image.load();image=image.convert('RGB');image.thumbnail((700,535));x=i%2*700;y=i//2*580;board.paste(image,(x,y+40));draw.text((x+12,y+6),labels[row['view']],font=font,fill='black')
    board.save(OUT/'final-renders/prancha.png')
    (HERE/'production.json').write_text(json.dumps({'asset_id':owner['asset_id'],'owner':owner['owner'],'status':'published_browser_acceptance_pending','sha256':h,'metadata':metadata,'recipe':recipe_checks(),'pending':['real canonical launcher','human aesthetic approval','Godot, collision/LOD/gameplay integration']},ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(metadata,ensure_ascii=False))


def verify():
    owner=claim();objects,audit,geometry,render=evidence(MODEL);h=sha(MODEL);metadata=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'));assert metadata['sha256']==h and metadata['meshes']==len(objects) and metadata['triangles']==sum(len(v) for v in objects.values())
    browser=json.loads((OUT/'viewer/browser-validation.json').read_text());assert browser['sha256']==h and browser['meshes']==metadata['meshes'] and browser['orbit'] and browser['zoom'] and not browser['render_errors'];assert len(browser['results'])==3 and {x['mode'] for x in browser['results']}=={'close','crash','unchanged-reopen'}
    for row in browser['results']:assert row['sha256']==h and row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'] and row['launcher_exit']==0 and row['server_identity'] and row['browser_identity']
    baseline=json.loads((OUT/'protected-baseline.json').read_text());changes=[{'path':p,'before':value,'current':sha(ROOT/p) if (ROOT/p).is_file() else None} for p,value in baseline.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=value]
    critical=[r for r in changes if r['path']=='project.godot' or r['path'].startswith(('scripts/','scenes/','docs/context/'))];assert not critical,critical
    result={'asset_id':owner['asset_id'],'status':'PASS: offline resource and real-window review, not engine or human approval','model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'meshes':metadata['meshes'],'triangles':metadata['triangles'],'dimensions_y_up_m':metadata['dimensions_y_up_m'],'embedded_images':metadata['embedded_images'],'geometry_check_groups':len(geometry['checks']),'negative_controls':len(geometry['negative_controls_detected']),'contact_relations':geometry['contact_relations'],'pair_count':geometry['pair_count'],'grille_gap_rays':30,'rib_rays':11,'render_views':len(render['images']),'baseline':{'total':len(baseline),'unchanged':len(baseline)-len(changes),'changes':changes},'viewer':{'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'base_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'model_bytes':MODEL.stat().st_size,'all_owned_listeners_closed':True},'central_stop_present':Path('C:/Projects/regression-automation/state/STOP').exists(),'limits':metadata['limitations'],'human_approval':'pending','engine_gameplay_lod_collision':'not run; pending'}
    (OUT/'delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');record=json.loads((HERE/'production.json').read_text(encoding='utf8'));record['status']='delivered_for_evaluation';record['pending']=['human aesthetic approval','Godot/collision/LOD/gameplay integration'];record['delivery_report']='output/industrial-generator-enclosure/delivery.json';(HERE/'production.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    owner['status']='delivered';owner['delivery_model']=result['model'];owner['delivery_sha256']=h;(HERE/'ownership.json').write_text(json.dumps(owner,ensure_ascii=False,indent=2),encoding='utf8');assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))['delivery_sha256']==sha(MODEL);print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    if sys.argv[1:] not in [['publish'],['verify']]:raise SystemExit('expected publish or verify')
    publish() if sys.argv[1]=='publish' else verify()
