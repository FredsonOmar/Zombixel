"""Final bridge acceptance: real canonical resource and hash-bound evidence.
Run only after technical production, inspected rendering and real launcher QA.
This verifier never builds geometry, launches Godot or changes foreign files.
"""
from pathlib import Path
import hashlib,json,socket,subprocess,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/masonry-arch-bridge'
MODEL=ROOT/'assets/environment_3d/masonry_arch_bridge/ponte_alvenaria_arco.glb'
ID='masonry_arch_bridge';OWNER='fuel-market-urban-industrial-follow-on'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def run_check(name,model):
    process=subprocess.run([sys.executable,'-B',str(HERE/(name+'.py')),str(model)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/('parent-final-'+name+'.log')).write_bytes(process.stdout)
    if process.returncode:raise RuntimeError(name+': '+process.stdout.decode('utf8',errors='replace')[-3000:])
    # A zero exit alone is insufficient. Require structured affirmative proof.
    try:report=json.loads(process.stdout)
    except ValueError as error:raise RuntimeError(name+' must emit one JSON report') from error
    if report.get('passed') is not True:raise ValueError(name+' has no passing report')
    if report.get('sha256')!=sha(model):raise ValueError(name+' must bind exact model SHA256')
    save(OUT/('parent-final-'+name+'.json'),report)
    return report


def main():
    claim=read(HERE/'ownership.json');assert claim['asset_id']==ID and claim['owner']==OWNER
    h=sha(MODEL);meta=read(MODEL.with_suffix('.asset.json'));assert meta['asset_id']==ID and meta['sha256']==h
    reports={name:run_check(name,MODEL) for name in ('audit_export','test_geometry','test_joints')}
    audit=reports['audit_export'];stats=audit['glb']['statistics']
    geometry=reports['test_geometry'];joints=reports['test_joints']
    expected_counts={'ground_support_samples':36,'upper_contact_samples':18,'aperture_samples':27,'intrados_samples':27,'deck_support_samples':27}
    assert all(len(geometry['checks'][name])==count for name,count in expected_counts.items())
    assert geometry['checks']['abutment_solid_hits']==6 and geometry['checks']['synthetic_curtain_hits']==27
    assert geometry['negative_controls']=={'missing_foot':True,'raised_parapets':True}
    assert joints['convex_pieces']==stats['meshes'] and len(joints['shells'])==stats['meshes']
    assert joints['duplicate_control_rejected'] and joints['synthetic_controls']==8
    assert not joints['positive_volume_pairs'] and not joints['same_facing_coplanar_overlaps']
    assert stats['meshes']==meta['meshes'] and stats['triangles']==meta['triangles'] and stats['triangles']>0
    repeat=read(OUT/'repeatability.json');assert repeat['identical'] and repeat['sha256']==h
    assert repeat['build_script_sha256']==sha(HERE/'build.py') and repeat['pipeline_sha256']==sha(HERE/'build_all.py')
    assert len(repeat['files'])==2
    for file in repeat['files']:assert sha(ROOT/file)==h
    for file,digest in repeat['dependencies'].items():assert sha(ROOT/file)==digest
    for source in meta['sources']:assert sha(ROOT/source['path'])==source['sha256']
    render=read(OUT/'staging/render-manifest.json');assert render['status']=='complete' and render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    assert len(render['images'])==4 and {r['view'] for r in render['images']}=={'hero','reverse','roof','detail'}
    for image in render['images']:
        path=ROOT/image['file'];assert sha(path)==image['sha256']
        with Image.open(path) as raster:raster.load()
    board=read(OUT/'board-manifest.json');assert board['model_sha256']==h and sha(ROOT/board['file'])==board['sha256']
    with Image.open(ROOT/board['file']) as raster:raster.load()
    browser=read(OUT/'viewer/browser-validation.json');assert browser['sha256']==h and browser['meshes']==meta['meshes'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
    assert [r['mode'] for r in browser['results']]==['close','crash','unchanged-reopen']
    for result in browser['results']:
        assert result['sha256']==h and result['launcher_exit']==0 and all(result[k] for k in ('listener_closed','supervisor_closed','browser_closed'))
    session=read(OUT/'viewer/review-session.json');assert session['closed_at'] and session['sha256']==h
    with socket.socket() as connection:
        connection.settimeout(.3);assert connection.connect_ex(('127.0.0.1',session['port']))!=0
    captures=[]
    for view in ('front','reverse','top','hero'):
        path=OUT/'viewer'/('browser-'+view+'.png')
        with Image.open(path) as raster:raster.load()
        captures.append({'view':view,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path)})
    baseline=read(OUT/'protected-baseline.json');drift=[]
    for file,digest in baseline.items():
        path=ROOT/file;current=sha(path) if path.is_file() else None
        if current!=digest:drift.append({'file':file,'baseline':digest,'current':current})
    preservation={'baseline_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'drift':drift,'action':'observed_only_not_restored','cause':'not_established'}
    save(OUT/'final-preservation.json',preservation)
    assert all(r['file'].startswith('assets/environment_3d/') and not r['file'].startswith('assets/environment_3d/'+ID+'/') and r['current'] for r in drift),'Unexpected gameplay/configuration drift'
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    report={'asset_id':ID,'state':'visual_resource_delivered_human_engine_integration_pending','model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,
            'meshes':meta['meshes'],'triangles':meta['triangles'],'bytes':MODEL.stat().st_size,'embedded_images':stats['decoded_images'],'dimensions_m_z_up':meta['dimensions_m_z_up'],
            'technical_reports':{name:'output/masonry-arch-bridge/parent-final-'+name+'.json' for name in reports},'repeatability':repeat,'board':board,'browser':browser,'captures':captures,'preservation':preservation,
            'entry_html_bytes':(OUT/'viewer/review.html').stat().st_size,'shared_renderer_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,
            'launcher':'Abrir modelo Ponte de alvenaria em arco.vbs','human_approval':'pending','godot':'not_run_STOP_preserved','collision_lod_integration':'pending','main_catalog_republished':False}
    save(OUT/'delivery.json',report)
    print('DELIVERY VERIFIED',h,'MESHES',meta['meshes'],'TRIANGLES',meta['triangles'],'PRESERVATION',preservation['unchanged_files'],'/',len(baseline))


if __name__=='__main__':main()
