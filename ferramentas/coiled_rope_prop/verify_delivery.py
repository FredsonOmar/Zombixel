"""Verify the exact canonical solid coiled rope visual prop, real evidence, then reconcile own statuses."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
from PIL import Image
import psutil
import numpy as np
import publish

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/coiled-rope-prop'
MODEL=ROOT/'assets/environment_3d/coiled_rope_prop/corda_enrolada.glb'
STATE='visual_resource_delivered_human_engine_integration_pending'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))

def save(path,data):
    temp=path.with_name(path.name+'.verified-candidate')
    def scalar(value):
        if isinstance(value,np.generic):return value.item()
        raise TypeError('Unsupported report value '+type(value).__name__)
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False,default=scalar)+'\n',encoding='utf8')
    os.replace(temp,path)
    assert read(path)==data

def main():
    token=publish.guard();h=sha(MODEL);meta=read(MODEL.with_suffix('.asset.json'))
    assert meta['asset_id']=='coiled_rope_prop' and meta['sha256']==h
    repeat=read(OUT/'repeatability.json');publish.validate_recipe(repeat,h)
    resource=publish.load('rope_final_resource',HERE/'check_resource.py').inspect(MODEL)
    geo=publish.load('rope_final_geo',HERE/'check_geometry.py')
    geometry=geo.inspect(geo.g.collect(MODEL))
    assert resource['passed'] and resource['sha256']==h and geometry['passed']
    assert geometry['nominal_match']['passed'] and geometry['nominal_match']['mapped_vertices']==2892
    assert geometry['topology']['passed'] and geometry['topology']['euler']==2
    assert geometry['datum']['passed'] and len(geometry['datum']['points'])==31 and all(r['passed'] for r in geometry['datum']['points'])
    for key,count in (('gap_rays',62),('end_rays',6)):
        assert len(geometry[key])==count and all(row['passed'] for row in geometry[key])
    negatives=geo.controls(geo.g.collect(MODEL));assert negatives['passed'] and len(negatives['checks'])==12
    geometry['negative_controls']=negatives
    assert resource['glb']['statistics']['meshes']==1 and resource['glb']['statistics']['triangles']==5780
    assert resource['tangent']['checked_corners']==17340 and resource['tangent']['bad_corners']==0
    assert resource['normal_winding']['corners']==17340
    precision=resource['tangent_precision'];assert precision['bad_length_or_orthogonality_corners']==0 and precision['max_tangent_length_error']<1e-5 and precision['max_abs_normal_dot_tangent']<1e-5
    preserved=read(OUT/'precision-preservation.json');assert preserved['final_sha256']==h and preserved['raw_sha256']==sha(OUT/'staging/raw-a.glb') and preserved['exact_oriented_POSITION_UV_material_triangle_multiset_equal'] is True
    for file,digest in meta['qa_dependencies'].items():assert sha(ROOT/file)==digest
    save(OUT/'parent-final-resources.json',resource)
    save(OUT/'parent-final-geometry.json',dict(geometry,sha256=h))
    test=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(HERE),'-p','test_*.py','-v'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/'parent-final-unittest.log').write_bytes(test.stdout)
    match=re.search(rb'Ran (\d+) tests',test.stdout)
    assert test.returncode==0 and match and int(match[1])==25 and test.stdout.rstrip().endswith(b'OK')
    render=read(OUT/'staging/render-manifest.json');review=read(OUT/'visual-review.json')
    assert render['status']=='complete' and render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    assert len(render['images'])==4 and {row['view'] for row in render['images']}=={'hero','reverse','roof','detail'}
    assert review['images']==render['images'] and review['model_sha256']==h
    for row in render['images']:
        path=ROOT/row['file'];assert sha(path)==row['sha256']
        with Image.open(path) as image:image.load()
    board=read(OUT/'board-manifest.json');assert board['model_sha256']==h and sha(ROOT/board['file'])==board['sha256']
    assert board['builder_sha256']==sha(HERE/'build_board.py') and board['images']==render['images']
    with Image.open(ROOT/board['file']) as image:image.load()
    browser=read(OUT/'viewer/browser-validation.json')
    assert browser['sha256']==h and browser['meshes']==1 and browser['render_meshes']==1
    assert all(browser[k] for k in ('orbit','zoom','framing_after_input','endpoint_controls')) and not browser['render_errors']
    assert [row['mode'] for row in browser['results']]==['close','crash','unchanged-reopen']
    for row in browser['results']:
        assert row['sha256']==h and row['launcher_exit']==0 and all(row[k] for k in ('listener_closed','supervisor_closed','browser_closed'))
    session=read(OUT/'viewer/review-session.json');assert session['sha256']==h and session['closed_at']
    with socket.socket() as conn:
        conn.settimeout(.3);assert conn.connect_ex(('127.0.0.1',session['port']))!=0
    assert not psutil.pid_exists(session['server_pid']) and not psutil.pid_exists(session['browser_pid'])
    captures=[]
    for view in ('front','reverse','top','hero'):
        path=OUT/'viewer'/('browser-'+view+'.png')
        with Image.open(path) as image:image.load()
        captures.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path)})
    baseline=read(OUT/'protected-baseline.json');drift=[]
    for file,digest in baseline.items():
        current=sha(ROOT/file) if (ROOT/file).is_file() else None
        if current!=digest:drift.append({'file':file,'baseline':digest,'current':current})
    preservation={'baseline_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'drift':drift,'action':'observed_only_not_restored','cause':'not_established_if_changed'}
    save(OUT/'final-preservation.json',preservation)
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    assert publish.guard()==token
    receipt={'asset_id':'coiled_rope_prop','state':STATE,'model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'meshes':1,'triangles':5780,'bytes':MODEL.stat().st_size,'dimensions_m_z_up':meta['dimensions_m_z_up'],'embedded_images':0,'solid_rope':True,'nominal_vertices':2892,'datum_points':31,'gap_rays':62,'solid_end_rays':6,'unit_tests':25,'tests_log':'output/coiled-rope-prop/parent-final-unittest.log','repeatability':'output/coiled-rope-prop/repeatability.json','resource_report':'output/coiled-rope-prop/parent-final-resources.json','geometry_report':'output/coiled-rope-prop/parent-final-geometry.json','board':board,'browser':browser,'captures':captures,'preservation':preservation,'recipe_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.cjs')},'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'launcher':'Abrir modelo Corda enrolada.vbs','human_approval':'pending','godot':'not_run_STOP_preserved','collision_lod_integration':'pending','main_catalog_republished':False,'limits':review['limitations']}
    save(OUT/'delivery.json',receipt)
    production=read(HERE/'production.json');claim=read(HERE/'ownership.json')
    assert claim['token']==token
    production.update(status=STATE,sha256=h,meshes=1,triangles=5780,delivery='output/coiled-rope-prop/delivery.json',record='docs/main/COILED_ROPE_PROP_PRODUCTION.md')
    meta.update(status=STATE,delivery='output/coiled-rope-prop/delivery.json')
    job=read(OUT/'parent-active-job.json');job.update(status='parent_validated_delivered',active_job=None,terminal_evidence='output/coiled-rope-prop/delivery.json',parent_remaining=[])
    save(HERE/'production.json',production);save(MODEL.with_suffix('.asset.json'),meta);save(OUT/'parent-active-job.json',job)
    claim['status']=STATE;save(HERE/'ownership.json',claim)
    print('DELIVERY VERIFIED',h,'1 mesh / 5780 triangles / 25 tests; solid spiral and both caps','preserved',preservation['unchanged_files'],'/',len(baseline))

if __name__=='__main__':main()
