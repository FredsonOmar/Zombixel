"""Publish only an audited, repeatable, rendered clothesline candidate."""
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
OUT=ROOT/'output/rural-clothesline'
STAGE=OUT/'staging'
MODEL=ROOT/'assets/environment_3d/rural_clothesline/varal_rural.glb'
OWNER='fuel-market-urban-industrial-follow-on'
ASSET_ID='rural_clothesline'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))


def claim():
    record=read(HERE/'ownership.json')
    assert record['asset_id']==ASSET_ID and record['owner']==OWNER
    assert record['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending')
    return record


def validate_repeat(repeat,h):
    required={('ferramentas/rural_clothesline/'+name) for name in ('build.py','audit_export.py','geometry_common.py','contact_common.py','test_geometry.py','test_joints.py','check_material.py')}
    required.update(('ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/fuel_station/validate.py','ferramentas/structure_completion_batch/tangent_check.py','ferramentas/bulk_material_storage_bays/test_joints.py'))
    dependencies=repeat.get('dependencies')
    if not isinstance(dependencies,dict) or not required.issubset(dependencies):
        raise ValueError('Missing required recipe dependencies')
    if not repeat.get('identical') or repeat.get('sha256')!=h or repeat.get('build_script_sha256')!=sha(HERE/'build.py') or repeat.get('pipeline_sha256')!=sha(HERE/'build_all.py'):
        raise ValueError('Repeatability recipe or artifact differs')
    for file,digest in dependencies.items():
        if sha(ROOT/file)!=digest:raise ValueError('Changed recipe dependency '+file)

def validate_replacement(current_digest,archive_digest,prior_meta):
    if (current_digest!=archive_digest or prior_meta.get('sha256')!=current_digest
            or prior_meta.get('asset_id')!=ASSET_ID or prior_meta.get('human_approval')!='pending'):
        raise ValueError('Refuse replacing an unarchived, foreign or aesthetically accepted revision')

def main():
    initial=claim()
    candidate=STAGE/'final-u-b.glb';h=sha(candidate)
    assert sha(STAGE/'final-u-a.glb')==h,'Two staged exports differ'
    repeat=read(OUT/'repeatability.json');validate_repeat(repeat,h)
    spec=importlib.util.spec_from_file_location('clothesline_publication_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
    auditor=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditor)
    audit=auditor.audit(candidate);assert audit['passed'],audit
    meta=read(candidate.with_suffix('.asset.json'));assert meta['asset_id']==ASSET_ID
    from check_material import inspect as inspect_material
    material=inspect_material(candidate);assert material['passed'] and material['sha256']==h
    for source in meta['sources']:assert sha(ROOT/source['path'])==source['sha256']
    render=read(STAGE/'render-manifest.json')
    assert render['status']=='complete' and render['model_sha256']==h and render['script_sha256']==sha(HERE/'render.py')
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

    stats=audit['glb']['statistics'];dims=audit['scene_geometry']['dimensions']
    meta.update(label='Varal rural vazio',sha256=h,meshes=stats['meshes'],triangles=stats['triangles'],dimensions_m_z_up=[dims[0],dims[2],dims[1]],status='visual_resource_published_browser_acceptance_pending',render_manifest='output/rural-clothesline/staging/render-manifest.json',human_approval='pending',godot='not_run_STOP_preserved',integration='not_authorized')
    current=claim();assert current['token']==initial['token']
    current_digest=sha(MODEL) if MODEL.exists() else None
    if current_digest is not None and current_digest!=h:
        archive=OUT/'prior-wrapped-u'
        prior_meta=read(MODEL.with_suffix('.asset.json'))
        assert prior_meta==read(archive/'varal_rural.asset.json'),'Prior metadata changed'
        validate_replacement(current_digest,sha(archive/'varal_rural.glb'),prior_meta)
    if current_digest!=h:
        MODEL.parent.mkdir(parents=True,exist_ok=True)
        temporary=MODEL.with_suffix('.glb.candidate');temporary.write_bytes(candidate.read_bytes())
        assert sha(temporary)==h;os.replace(temporary,MODEL)
    metadata=MODEL.with_suffix('.asset.json');temporary=metadata.with_suffix('.json.candidate')
    temporary.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(temporary,metadata)
    assert sha(MODEL)==h and read(metadata)['sha256']==h
    print('PUBLISHED',MODEL,h,'MESHES',stats['meshes'],'TRIANGLES',stats['triangles'])


if __name__=='__main__':main()
