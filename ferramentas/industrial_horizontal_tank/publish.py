"""Publish only the recovered, audited and inspected tank candidate."""
from pathlib import Path
import hashlib,importlib.util,json,os
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-horizontal-tank';STAGE=OUT/'staging'
MODEL=ROOT/'assets/environment_3d/industrial_horizontal_tank/reservatorio_horizontal.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    claim=json.loads((HERE/'ownership.json').read_text())
    scope=json.loads((ROOT/'ferramentas/urban_newsstand/continuous-batch.json').read_text())
    item=next(row for row in scope['items'] if row['id']=='industrial_horizontal_tank')
    assert claim['owner']==scope['owner'] and claim['token']==item['token']
    candidate=STAGE/'final-b.glb';h=sha(candidate)
    spec=importlib.util.spec_from_file_location('tank_publish_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    report=audit.audit(candidate);assert report['passed'],report
    proof=json.loads((OUT/'build-audit.json').read_text())
    assert proof['identical'] and len(proof['results'])==2 and all(row['sha256']==h for row in proof['results'])
    render=json.loads((STAGE/'render-manifest.json').read_text())
    assert render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    assert {row['view'] for row in render['images']}=={'hero','reverse','roof','detail'}
    for row in render['images']:
        p=ROOT/row['file'];assert sha(p)==row['sha256']
        with Image.open(p) as image:image.load()
    board=json.loads((OUT/'board-manifest.json').read_text())
    assert board['model_sha256']==h and sha(ROOT/board['board'])==board['board_sha256']
    source=json.loads((STAGE/'corrected-b.asset.json').read_text())
    for row in source['sources']:assert sha(ROOT/row['path'])==row['sha256']
    geometry=json.loads((STAGE/'final-b.geometry.json').read_text())
    assert geometry['closed_positive_winding_solids']==report['scene_geometry']['mesh_instances']
    assert geometry['saddle_shell_samples']==32 and geometry['max_gap_m']<1e-5
    dims=report['scene_geometry']['dimensions']
    source.update(label='Reservatório horizontal industrial',sha256=h,meshes=report['glb']['statistics']['meshes'],triangles=report['glb']['statistics']['triangles'],dimensions_m_z_up=[dims[0],dims[2],dims[1]],status='visual_resource_delivered_human_engine_integration_pending',render_manifest='output/industrial-horizontal-tank/staging/render-manifest.json',geometry_report='output/industrial-horizontal-tank/staging/final-b.geometry.json')
    if MODEL.exists():assert sha(MODEL)==h,'Refuse replacing an unrelated published revision'
    else:
        MODEL.parent.mkdir(parents=True,exist_ok=True)
        temp=MODEL.with_suffix('.glb.candidate');temp.write_bytes(candidate.read_bytes());assert sha(temp)==h;os.replace(temp,MODEL)
    metadata=MODEL.with_suffix('.asset.json');temp=metadata.with_suffix('.json.candidate')
    temp.write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(temp,metadata)
    assert sha(MODEL)==h and json.loads(metadata.read_text(encoding='utf8'))['sha256']==h
    print('PUBLISHED',MODEL,h)
