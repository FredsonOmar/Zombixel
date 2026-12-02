"""Reconcile canonical weighbridge, staged proofs, views and preservation."""
from pathlib import Path
import hashlib,json,socket,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/truck-weighbridge';MODEL=ROOT/'assets/environment_3d/truck_weighbridge/balanca_rodoviaria.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    claim=read(HERE/'ownership.json');assert claim['asset_id']=='truck_weighbridge' and claim['owner']=='fuel-market-urban-industrial-follow-on'
    h=sha(MODEL);meta=read(MODEL.with_suffix('.asset.json'));assert meta['sha256']==h
    reports={}
    for name in ('audit_export','test_geometry','test_joints'):
        result=subprocess.run([sys.executable,'-B',str(HERE/(name+'.py')),str(MODEL)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (OUT/('final-'+name+'.log')).write_bytes(result.stdout)
        assert result.returncode==0,result.stdout.decode('utf8',errors='replace')
        data=json.loads(result.stdout);assert data['passed'] and data['sha256']==h;reports[name]=data
        save(OUT/('final-'+name+'.json'),data)
    audit=reports['audit_export'];geom=reports['test_geometry'];joints=reports['test_joints']
    assert meta['meshes']==audit['glb']['statistics']['meshes']==15
    assert meta['triangles']==audit['glb']['statistics']['triangles']==172
    assert len(geom['checks']['shells'])==15
    assert len(geom['checks']['support_samples'])==24 and len(geom['checks']['lane_samples'])==378
    assert len(geom['checks']['guide_support_samples'])==24 and len(geom['checks']['pedestal_ground_samples'])==9
    assert all(geom['real_mesh_controls'].values()) and len(geom['real_mesh_controls'])==6
    assert joints['real_mesh_duplicate_control_rejected'] and not joints['positive_volume_pairs'] and not joints['same_facing_coplanar_overlaps']
    repeat=read(OUT/'repeatability.json');assert repeat['identical'] and repeat['sha256']==h
    assert repeat['build_script_sha256']==sha(HERE/'build.py') and repeat['pipeline_sha256']==sha(HERE/'build_all.py')
    for file in repeat['files']:assert sha(ROOT/file)==h
    provenance=read(ROOT/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json')
    assert {s['path']:s['sha256'] for s in meta['sources']}=={s['path']:s['sha256'] for s in provenance['files']}
    for source in meta['sources']:assert sha(ROOT/source['path'])==source['sha256']
    render=read(OUT/'staging/render-manifest.json');assert render['status']=='complete' and render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    views={i['view']:i for i in render['images']};assert set(views)=={'hero','reverse','roof','detail'}
    labels={'hero':'Visão geral','reverse':'Verso','roof':'Vista elevada','detail':'Junção rampa / plataforma'}
    board=Image.new('RGB',(1400,1040),'#f2f2ef');draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    draw.text((14,8),'Balança rodoviária estática — avaliação estética pendente',font=font,fill='#25362e')
    for i,(view,label) in enumerate(labels.items()):
        source=ROOT/views[view]['file'];assert sha(source)==views[view]['sha256']
        with Image.open(source) as im:im.load();board.paste(im.convert('RGB').resize((700,455)),((i%2)*700,46+(i//2)*490))
        draw.text(((i%2)*700+12,502+(i//2)*490),label,font=font,fill='#25362e')
    board.save(OUT/'prancha-entrega.jpg',quality=94)
    browser=read(OUT/'viewer/browser-validation.json');assert browser['sha256']==h and browser['meshes']==15 and browser['orbit'] and browser['zoom'] and browser['render_errors']==[]
    assert [row['mode'] for row in browser['results']]==['close','crash','unchanged-reopen']
    for row in browser['results']:assert row['sha256']==h and row['launcher_exit']==0 and all(row[k] for k in ('listener_closed','supervisor_closed','browser_closed'))
    session=read(OUT/'viewer/review-session.json');assert session['closed_at'] and session['sha256']==h
    with socket.socket() as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',session['port']))!=0
    board=Image.new('RGB',(1200,870),'#f2f2ef');captures=[]
    for i,view in enumerate(('front','reverse','top','hero')):
        path=OUT/'viewer'/('browser-'+view+'.png')
        with Image.open(path) as im:im.load();board.paste(im.convert('RGB').resize((600,410)),((i%2)*600,(i//2)*430))
        captures.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path)})
    board.save(OUT/'prancha-browser.jpg',quality=94)
    baseline=read(OUT/'protected-baseline.json');drift=[]
    for file,digest in baseline.items():
        path=ROOT/file;current=sha(path) if path.is_file() else None
        if current!=digest:drift.append({'file':file,'baseline':digest,'current':current})
    save(OUT/'final-preservation.json',{'baseline_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'drift':drift,'action':'observed_not_restored','cause':'not_established'})
    assert all(d['file'].startswith('assets/environment_3d/') and not d['file'].startswith('assets/environment_3d/truck_weighbridge/') and d['current'] for d in drift),'Unexpected gameplay/configuration baseline drift'
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    report={'asset_id':'truck_weighbridge','state':'visual_resource_delivered_human_engine_integration_pending','model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'meshes':15,'triangles':172,'bytes':MODEL.stat().st_size,'embedded_images':audit['glb']['statistics']['decoded_images'],'dimensions_m_z_up':meta['dimensions_m_z_up'],
            'checks':{'support_samples':24,'guide_support_samples':24,'pedestal_ground_samples':9,'lane_rays':378,'real_mesh_negative_controls':6,'synthetic_joint_controls':joints['synthetic_controls'],'convex_candidate_pairs':joints['candidate_pairs']},
            'repeatability':repeat,'browser':browser,'captures':captures,'protected_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'external_namespace_drift':drift,
            'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,'launcher':'Abrir modelo Balanca rodoviaria.vbs',
            'board':{'file':'output/truck-weighbridge/prancha-entrega.jpg','sha256':sha(OUT/'prancha-entrega.jpg')},'human_approval':'pending','godot':'not_run_STOP_preserved','collision_lod_integration':'pending','main_catalog_republished':False,
            'limits':['Static artistic approximation, no functioning scale or engineering certification.','Simple analytic painted metal, repeated concrete maps, narrow sampled guide bearing strip.','Individual GLB/metadata replacements, not a crash-atomic pair.']}
    save(OUT/'delivery.json',report)
    print('DELIVERY VERIFIED',h,'MESHES',15,'TRIANGLES',172,'BYTES',MODEL.stat().st_size,'PRESERVATION',len(baseline)-len(drift),'/',len(baseline))

if __name__=='__main__':main()
