"""Publish only an audited, repeatable, rendered inclined_conveyor candidate."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-inclined-conveyor'
STAGE=OUT/'staging'
MODEL=ROOT/'assets/environment_3d/industrial_inclined_conveyor/esteira_inclinada.glb'
OWNER='fuel-market-urban-industrial-follow-on'
ASSET_ID='industrial_inclined_conveyor'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))


def claim():
    record=read(HERE/'ownership.json')
    assert record['asset_id']==ASSET_ID and record['owner']==OWNER
    assert record['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending')
    return record


def main():
    initial=claim()
    candidate=STAGE/'final-b.glb';h=sha(candidate)
    assert sha(STAGE/'final-a.glb')==h,'Two staged exports differ'
    spec=importlib.util.spec_from_file_location('inclined_conveyor_publication_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    auditor=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditor)
    audit=auditor.audit(candidate);assert audit['passed'],audit
    meta=read(candidate.with_suffix('.asset.json'));assert meta['asset_id']==ASSET_ID
    for source in meta['sources']:assert sha(ROOT/source['path'])==source['sha256']
    render=read(STAGE/'render-manifest.json')
    assert render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
    assert len(render['images'])==4 and {row['view'] for row in render['images']}=={'hero','reverse','roof','detail'}
    for image in render['images']:
        path=ROOT/image['file'];assert sha(path)==image['sha256']
        with Image.open(path) as raster:raster.load()
    result=subprocess.run([sys.executable,'-B',str(HERE/'test_geometry.py'),str(candidate)],cwd=ROOT,text=True,encoding='utf8',errors='replace',stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/'parent-publication-geometry.log').write_text(result.stdout,encoding='utf8')
    assert result.returncode==0,result.stdout
    geometry=json.loads(result.stdout);assert geometry['passed'] is True and geometry['sha256']==h
    joints=subprocess.run([sys.executable,'-B',str(HERE/'test_joints.py'),str(candidate)],cwd=ROOT,text=True,encoding='utf8',errors='replace',stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/'parent-publication-joints.log').write_text(joints.stdout,encoding='utf8')
    assert joints.returncode==0,joints.stdout
    joint_report=json.loads(joints.stdout);assert joint_report['passed'] is True and joint_report['sha256']==h
    shells=subprocess.run([sys.executable,'-B',str(HERE/'test_shells.py'),str(candidate)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/'parent-publication-shells.log').write_bytes(shells.stdout)
    shell_report=json.loads(shells.stdout);assert shells.returncode==0 and shell_report['passed'] and shell_report['sha256']==h
    repeat=read(OUT/'repeatability.json')
    assert repeat['identical'] and repeat['sha256']==h and repeat['build_script_sha256']==sha(HERE/'build.py') and repeat['pipeline_sha256']==sha(HERE/'build_all.py')
    for file,digest in repeat['dependencies'].items():assert sha(ROOT/file)==digest
    stats=audit['glb']['statistics'];dims=audit['scene_geometry']['dimensions']
    meta.update(label='Esteira industrial inclinada',sha256=h,meshes=stats['meshes'],triangles=stats['triangles'],dimensions_m_z_up=[dims[0],dims[2],dims[1]],status='visual_resource_published_browser_acceptance_pending',render_manifest='output/industrial-inclined-conveyor/staging/render-manifest.json',human_approval='pending',godot='not_run_STOP_preserved',integration='not_authorized')
    current=claim();assert current['token']==initial['token']
    if MODEL.exists():assert sha(MODEL)==h,'Refuse replacing another published revision'
    else:
        MODEL.parent.mkdir(parents=True,exist_ok=True)
        temporary=MODEL.with_suffix('.glb.candidate');temporary.write_bytes(candidate.read_bytes())
        assert sha(temporary)==h;os.replace(temporary,MODEL)
    metadata=MODEL.with_suffix('.asset.json');temporary=metadata.with_suffix('.json.candidate')
    temporary.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(temporary,metadata)
    assert sha(MODEL)==h and read(metadata)['sha256']==h
    print('PUBLISHED',MODEL,h,'MESHES',stats['meshes'],'TRIANGLES',stats['triangles'])


if __name__=='__main__':main()
