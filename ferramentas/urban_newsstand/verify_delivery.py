"""Reconcile the recovered three-design delivery; never rebuild or launch engines."""
from pathlib import Path
import hashlib
import importlib.util
import json
import socket
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))
spec=importlib.util.spec_from_file_location('batch_delivery_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
audit_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit_module)
LAUNCHERS={
 'urban_newsstand':'Abrir modelo Quiosque de jornais.vbs',
 'concrete_box_culvert':'Abrir modelo Bueiro de concreto.vbs',
 'industrial_horizontal_tank':'Abrir modelo Reservatorio horizontal.vbs',
}

def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    scope=read(HERE/'continuous-batch.json')
    recovered={row['id']:row for row in read(ROOT/'output/urban-newsstand/recovery-state.json')}
    assert len(scope['items'])==len(recovered)==3
    rows=[]
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    for item in scope['items']:
        asset_id=item['id'];tool=ROOT/'ferramentas'/asset_id;out=ROOT/'output'/item['output']
        claim=read(tool/'ownership.json')
        assert claim['owner']==scope['owner'] and claim['token']==item['token']
        model=ROOT/'assets/environment_3d'/asset_id/item['model_file'];h=sha(model)
        record=recovered[asset_id]
        assert record['canonical_exists'] and record['sha256']==h
        meta=read(model.with_suffix('.asset.json'));assert meta['sha256']==h
        for source in meta['sources']:assert sha(ROOT/source['path'])==source['sha256']
        report=audit_module.audit(model);assert report['passed'],report
        stats=report['glb']['statistics']
        assert all(meta[key]==stats[key]==record[key] for key in ('meshes','triangles'))
        render=read(out/'staging/render-manifest.json')
        assert render['model_sha256']==h and render['script_sha256']==sha(tool/'render.py')
        assert {row['view'] for row in render['images']}=={'hero','reverse','roof','detail'}
        for image in render['images']:
            path=ROOT/image['file'];assert sha(path)==image['sha256']
            with Image.open(path) as raster:raster.load()
        board=read(out/'board-manifest.json')
        assert board['model_sha256']==h and sha(ROOT/board['board'])==board['board_sha256']
        browser=read(out/'viewer/browser-validation.json')
        assert browser['sha256']==h and browser['meshes']==meta['meshes']
        assert browser['orbit'] and browser['zoom'] and not browser['render_errors']
        assert [row['mode'] for row in browser['results']]==['close','crash','unchanged-reopen']
        for result in browser['results']:
            assert result['sha256']==h and result['launcher_exit']==0
            assert all(result[key] for key in ('listener_closed','supervisor_closed','browser_closed'))
        session=read(out/'viewer/review-session.json');assert session['sha256']==h and session['closed_at']
        with socket.socket() as connection:
            connection.settimeout(.3);assert connection.connect_ex(('127.0.0.1',session['port']))!=0
        page=out/'viewer/review.html';assert 'base64' not in page.read_text(encoding='utf8').lower()
        browser_board=Image.new('RGB',(1200,890),'#f4f4f1');draw=ImageDraw.Draw(browser_board)
        draw.text((12,8),item['label']+' — navegador real',font=font,fill='#24332b')
        captures=[]
        for index,view in enumerate(('front','reverse','top','hero')):
            image=out/'viewer'/('browser-'+view+'.png')
            with Image.open(image) as raster:
                raster.load();browser_board.paste(raster.convert('RGB').resize((600,410)),((index%2)*600,45+(index//2)*420))
            captures.append({'view':view,'file':image.relative_to(ROOT).as_posix(),'sha256':sha(image)})
        target=out/'prancha-browser.jpg';browser_board.save(target,quality=94)
        row={
          'id':asset_id,'label':item['label'],'model':model.relative_to(ROOT).as_posix(),
          'sha256':h,'bytes':model.stat().st_size,'meshes':meta['meshes'],'triangles':meta['triangles'],
          'embedded_images':stats['decoded_images'],'world_bounds':report['scene_geometry'],
          'launcher':LAUNCHERS[asset_id],'entry_html_bytes':page.stat().st_size,
          'runtime_shared_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,
          'vendor_shared_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,
          'render_manifest':(out/'staging/render-manifest.json').relative_to(ROOT).as_posix(),
          'board':board,'browser_report':browser,'browser_captures':captures,
          'browser_board':{'file':target.relative_to(ROOT).as_posix(),'sha256':sha(target)},
          'source_files':[{ 'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path)} for path in sorted(tool.iterdir()) if path.is_file() and path.suffix in ('.py','.cjs')],
          'state':'visual_resource_delivered_for_review',
          'human_approval':'pending','godot_import':'not_run','gameplay_regression':'not_run_STOP_preserved',
          'collision_lod_integration':'pending','main_catalog_republished':False,
        }
        assert (ROOT/row['launcher']).is_file()
        write_json(out/'delivery.json',row);rows.append(row)
    baseline=read(ROOT/'output/urban-newsstand/batch-protected-baseline.json')
    drift=[]
    for name,expected in baseline.items():
        path=ROOT/name;actual=sha(path) if path.exists() else None
        if actual!=expected:drift.append({'file':name,'baseline_sha256':expected,'current_sha256':actual,'action':'observed_only_not_restored','cause':'not_established_by_this_verifier'})
    assert all(row['file'].startswith('assets/environment_3d/') for row in drift),'Gameplay/configuration baseline drift requires investigation'
    preservation={'baseline_files':len(baseline),'unchanged_files':len(baseline)-len(drift),'drift':drift}
    write_json(ROOT/'output/urban-newsstand/final-preservation.json',preservation)
    summary=read(ROOT/'output/urban-newsstand/batch-board-manifest.json')
    assert sha(ROOT/summary['file'])==summary['sha256']
    assert {row['asset_id']:row['model_sha256'] for row in summary['items']}=={row['id']:row['sha256'] for row in rows}
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists()
    delivery={'designs':len(rows),'glb_files':len(rows),'total_triangles':sum(row['triangles'] for row in rows),
              'total_model_bytes':sum(row['bytes'] for row in rows),'items':rows,'preservation':preservation,
              'summary_board':summary['file'],'STOP_preserved':True,
              'qualification':'Asset and browser evidence only; no human approval, Godot or gameplay acceptance.'}
    write_json(ROOT/'output/urban-newsstand/batch-delivery.json',delivery)
    print(json.dumps({k:v for k,v in delivery.items() if k not in ('items','preservation')},ensure_ascii=False,indent=2))
    print('BASELINE',preservation['unchanged_files'],'/',preservation['baseline_files'])

if __name__=='__main__':main()
