"""Verify the exact canonical stylized extracted fiber visual prop, real evidence, then reconcile own statuses."""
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
OUT=ROOT/'output/harvested-fiber-tuft'
MODEL=ROOT/'assets/environment_3d/harvested_fiber_tuft/fibras_colhidas.glb'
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
    assert meta['asset_id']=='harvested_fiber_tuft' and meta['sha256']==h
    repeat=read(OUT/'repeatability.json');publish.validate_recipe(repeat,h)
    resource=publish.load('fiber_final_resource',HERE/'check_resource.py').inspect(MODEL)
    geo=publish.load('fiber_final_geo',HERE/'check_geometry.py')
    geometry=geo.inspect(geo.g.collect(MODEL))
    assert resource['passed'] and resource['sha256']==h and geometry['passed']
    assert len(geometry['strands'])==9 and all(r['passed'] and r['topology']['euler']==2 for r in geometry['strands'])
    assert len(geometry['datum'])==45 and all(r['passed'] for r in geometry['datum'])
    assert len(geometry['separation'])==36 and all(r['passed'] for r in geometry['separation'])
    assert len(geometry['end_rays'])==18 and all(r['passed'] for r in geometry['end_rays'])
    assert np.allclose(geometry['dimensions'],geometry['expected_dimensions'],rtol=0,atol=1e-5)
    negatives=geo.controls(geo.g.collect(MODEL));assert negatives['passed'] and len(negatives['strands'])==9 and len(negatives['global'])==2
    geometry['negative_controls']=negatives
    assert resource['glb']['statistics']['meshes']==9 and resource['glb']['statistics']['triangles']==1260
    assert resource['tangent']['checked_corners']==3780 and resource['tangent']['bad_corners']==0
    assert resource['normal_winding']['corners']==3780
    assert resource['tangent_precision']['bad_length_or_orthogonality_corners']==0
    for file,digest in meta['qa_dependencies'].items():assert sha(ROOT/file)==digest
    save(OUT/'parent-final-resources.json',resource)
    save(OUT/'parent-final-geometry.json',dict(geometry,sha256=h))
    test=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(HERE),'-p','test_*.py','-v'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/'parent-final-unittest.log').write_bytes(test.stdout)
    match=re.search(rb'Ran (\d+) tests',test.stdout)
    assert test.returncode==0 and match and int(match[1])==24 and test.stdout.rstrip().endswith(b'OK')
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
    assert browser['sha256']==h and browser['meshes']==9 and browser['render_meshes']==9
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
    receipt={'asset_id':'harvested_fiber_tuft','state':STATE,'model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'meshes':9,'triangles':1260,'bytes':MODEL.stat().st_size,'dimensions_m_z_up':meta['dimensions_m_z_up'],'embedded_images':0,'loose_extracted_fiber_study':True,'strands':9,'datum_points':45,'separated_pairs':36,'solid_end_rays':18,'unit_tests':24,'tests_log':'output/harvested-fiber-tuft/parent-final-unittest.log','repeatability':'output/harvested-fiber-tuft/repeatability.json','resource_report':'output/harvested-fiber-tuft/parent-final-resources.json','geometry_report':'output/harvested-fiber-tuft/parent-final-geometry.json','board':board,'browser':browser,'captures':captures,'preservation':preservation,'recipe_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.cjs')},'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'launcher':'Abrir modelo Fibras colhidas.vbs','human_approval':'pending','godot':'not_run_STOP_preserved','collision_lod_integration':'pending','main_catalog_republished':False,'limits':review['limitations']}
    save(OUT/'delivery.json',receipt)
    production=read(HERE/'production.json');claim=read(HERE/'ownership.json')
    assert claim['token']==token
    production.update(status=STATE,sha256=h,meshes=9,triangles=1260,delivery='output/harvested-fiber-tuft/delivery.json',record='docs/main/HARVESTED_FIBER_TUFT_PRODUCTION.md')
    meta.update(status=STATE,delivery='output/harvested-fiber-tuft/delivery.json')
    job=read(OUT/'parent-active-job.json');job.update(status='parent_validated_delivered',active_job=None,terminal_evidence='output/harvested-fiber-tuft/delivery.json',parent_remaining=[])
    save(HERE/'production.json',production);save(MODEL.with_suffix('.asset.json'),meta);save(OUT/'parent-active-job.json',job)
    claim['status']=STATE;save(HERE/'ownership.json',claim)
    print('DELIVERY VERIFIED',h,'9 meshes / 1260 triangles / 24 tests; nominal separated tapered strands','preserved',preservation['unchanged_files'],'/',len(baseline))

if __name__=='__main__':main()
