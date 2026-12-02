"""Reconcile current model, geometry, reproducibility, renders and real viewer."""
from pathlib import Path
import hashlib
import json
import socket
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/bulk-material-storage-bays'
MODEL=ROOT/'assets/environment_3d/bulk_material_storage_bays/baias_agregados.glb'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    h=sha(MODEL);meta=read(MODEL.with_suffix('.asset.json'));assert meta['sha256']==h
    for name in ('audit_export.py','test_geometry.py','test_joints.py','test_viewer_infrastructure.py'):
        args=[sys.executable,'-B',str(HERE/name)]
        if name!='test_viewer_infrastructure.py':args.append(str(MODEL))
        p=subprocess.run(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (OUT/('final-'+name+'.log')).write_bytes(p.stdout)
        assert p.returncode==0,p.stdout.decode('utf8',errors='replace')
    audit=read(OUT/'build-audit.json');geometry=read(OUT/'geometry-audit.json');joints=read(OUT/'joint-audit.json')
    assert all(row['passed'] and row['sha256']==h for row in (audit,geometry,joints))
    assert all(meta[k]==audit['glb']['statistics'][k] for k in ('meshes','triangles'))
    assert len(geometry['checks']['shells'])==55 and len(geometry['checks']['support_samples'])==25
    assert geometry['checks']['roof_rays']['clear']==geometry['checks']['roof_rays']['synthetic_lid_detected']==36
    assert joints['real_mesh_duplicate_control_rejected'] and not joints['positive_volume_pairs'] and not joints['same_facing_coplanar_overlaps']
    repeat=read(OUT/'repeatability.json');assert repeat['identical'] and repeat['sha256']==h
    assert repeat['build_script_sha256']==sha(HERE/'build.py') and repeat['pipeline_sha256']==sha(HERE/'build_all.py')
    for file in repeat['files']:assert sha(ROOT/file)==h
    provenance=read(ROOT/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json')
    expected={row['path']:row['sha256'] for row in provenance['files']}
    assert {row['path']:row['sha256'] for row in meta['sources']}==expected
    for file,digest in expected.items():assert sha(ROOT/file)==digest
    render=read(OUT/'staging/render-manifest.json')
    assert render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    images={row['view']:row for row in render['images']};assert set(images)=={'hero','reverse','roof','detail'}
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    board=Image.new('RGB',(1400,1040),'#f2f2ef');draw=ImageDraw.Draw(board)
    draw.text((14,8),'Baias externas de agregados — avaliação estética pendente',font=font,fill='#25362e')
    labels={'hero':'Visão geral','reverse':'Verso','roof':'Compartimentos abertos','detail':'Detalhe frontal / dreno cosmético'}
    for i,(view,label) in enumerate(labels.items()):
        row=images[view];file=ROOT/row['file'];assert sha(file)==row['sha256']
        with Image.open(file) as image:image.load();board.paste(image.convert('RGB').resize((700,455)),((i%2)*700,46+(i//2)*490))
        draw.text(((i%2)*700+12,46+(i//2)*490+456),label,font=font,fill='#25362e')
    board.save(OUT/'prancha-entrega.jpg',quality=94)
    browser=read(OUT/'viewer/browser-validation.json')
    assert browser['sha256']==h and browser['meshes']==meta['meshes'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert [row['mode'] for row in browser['results']]==['close','crash','unchanged-reopen']
    for result in browser['results']:
        assert result['sha256']==h and result['launcher_exit']==0 and all(result[k] for k in ('listener_closed','supervisor_closed','browser_closed'))
    session=read(OUT/'viewer/review-session.json');assert session['closed_at'] and session['sha256']==h
    with socket.socket() as connection:connection.settimeout(.3);assert connection.connect_ex(('127.0.0.1',session['port']))!=0
    captures=[];board=Image.new('RGB',(1200,870),'#f2f2ef')
    for i,view in enumerate(('front','reverse','top','hero')):
        p=OUT/'viewer'/('browser-'+view+'.png')
        with Image.open(p) as image:image.load();board.paste(image.convert('RGB').resize((600,410)),((i%2)*600,(i//2)*430))
        captures.append({'view':view,'file':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
    board.save(OUT/'prancha-browser.jpg',quality=94)
    baseline=read(OUT/'protected-baseline.json');drift=[]
    for file,digest in baseline.items():
        p=ROOT/file;current=sha(p) if p.is_file() else None
        if digest!=current:drift.append({'file':file,'baseline':digest,'current':current})
    acknowledged=read(OUT/'observed-concurrent-drift.json')['files']
    observed_names=set(acknowledged)|{
        'assets/environment_3d/soviet_housing/bloco_baixo_video_conservado.glb',
        'assets/environment_3d/soviet_housing/bloco_baixo_video_envelhecido.glb',
    }
    # These are actively edited namespaces owned elsewhere. Record their
    # exact observed bytes without pretending they are frozen acceptance
    # inputs for this model. Any other baseline drift still aborts.
    assert all(row['file'] in observed_names and row['current'] is not None for row in drift),drift
    save(OUT/'final-preservation.json',{'baseline_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'observed_external_namespace_drift':drift,'action':'not_restored','cause':'not_established'})
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    claim=read(HERE/'ownership.json');assert claim['owner']=='fuel-market-urban-industrial-follow-on'
    report={'asset_id':claim['asset_id'],'state':'visual_resource_delivered_human_engine_integration_pending','model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,
            'meshes':meta['meshes'],'triangles':meta['triangles'],'bytes':MODEL.stat().st_size,'embedded_images':audit['glb']['statistics']['decoded_images'],
            'dimensions_m_z_up':meta['dimensions_m_z_up'],'repeatability':repeat,'joint_checks':joints,'support_samples':25,'compartment_rays':36,
            'browser':browser,'browser_captures':captures,'protected_files':len(baseline),'protected_files_unchanged':len(baseline)-len(drift),'observed_external_namespace_drift':drift,
            'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,
            'launcher':'Abrir modelo Baias de agregados.vbs','board':{'file':'output/bulk-material-storage-bays/prancha-entrega.jpg','sha256':sha(OUT/'prancha-entrega.jpg')},
            'human_approval':'pending','godot':'not_run_STOP_preserved','collision_lod_gameplay_integration':'pending','main_catalog_republished':False,
            'limitations':['One static design with three compartments; drainage is cosmetic.','Repeated concrete texture, sharp edges and simple coping; no structural certification.','Publication is individual model/metadata replacements, not a crash-atomic pair.','Initial joint observer falsely flagged 0.15 micrometre exported FLOAT drift; evidence preserved, no geometry changed.']}
    save(OUT/'delivery.json',report)
    print('DELIVERY VERIFIED',h,'MESHES',meta['meshes'],'TRIANGLES',meta['triangles'],'PRESERVATION',len(baseline)-len(drift),'/',len(baseline))

if __name__=='__main__':main()
