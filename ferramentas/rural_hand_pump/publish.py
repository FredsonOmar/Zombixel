"""Publish the exact repeatable, geometry/resource-audited and reviewed static original rural hand pump visual prop."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rural-hand-pump'
MODEL=ROOT/'assets/environment_3d/rural_hand_pump/bomba_manual_rural.glb'
ID='rural_hand_pump'
OWNER='fuel-market-urban-industrial-follow-on'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
read=lambda path:json.loads(path.read_text(encoding='utf8'))

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def guard():
    claim=read(HERE/'ownership.json');prod=read(HERE/'production.json')
    if claim.get('asset_id')!=ID or prod.get('asset_id')!=ID or claim.get('owner')!=OWNER or prod.get('owner')!=OWNER or not claim.get('token') or claim.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
        raise ValueError('Own claim/production identity mismatch')
    return claim['token']

def validate_recipe(repeat,h):
    required={'ferramentas/rural_hand_pump/'+name for name in ('build.py','build_pair.py','check_resource.py')}
    required.update(('ferramentas/transfer_hose_prop/build.py','ferramentas/portable_fuel_container/build.py','ferramentas/rural_fence_stile/build_all.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/fuel_station/validate.py','ferramentas/structure_completion_batch/tangent_check.py'))
    if not isinstance(repeat.get('dependencies'),dict) or not required.issubset(repeat['dependencies']):
        raise ValueError('Missing required construction dependency')
    if not repeat.get('identical') or repeat.get('sha256')!=h or len(repeat.get('files',[]))!=2:
        raise ValueError('Missing matching fresh build pair')
    for file in repeat['files']:
        if sha(ROOT/file)!=h:
            raise ValueError('Fresh build bytes changed')
    for file,digest in repeat['dependencies'].items():
        if sha(ROOT/file)!=digest:
            raise ValueError('Construction dependency changed '+file)
    if repeat.get('sources')!=[]:
        raise ValueError('Analytical prop requires explicit empty image-source list')
    executable=repeat['authoring_executable']
    if sha(Path(executable['path']))!=executable['sha256']:
        raise ValueError('Authoring executable changed')
    exporter=repeat['exporter']
    if not exporter.get('python_sources'):
        raise ValueError('Missing exporter evidence')
    for file,digest in exporter['python_sources'].items():
        if sha(Path(exporter['path'])/file)!=digest:
            raise ValueError('glTF exporter changed')

def main():
    import sys
    builder=load('pump_publish_owned',HERE/'build.py');identity=builder.guard()
    candidate=OUT/'staging/final-pair-b.glb';h=sha(candidate)
    repeat=read(OUT/'repeatability.json');validate_recipe(repeat,h)
    rejected=[]
    for mutation in ('empty_dependencies','missing_builder','empty_exporter'):
        bad=copy.deepcopy(repeat)
        if mutation=='empty_dependencies':bad['dependencies']={}
        elif mutation=='missing_builder':bad['dependencies'].pop('ferramentas/rural_hand_pump/build.py')
        else:bad['exporter']['python_sources']={}
        try:validate_recipe(bad,h)
        except ValueError:rejected.append(mutation)
        else:raise ValueError('Invalid publication contract accepted '+mutation)
    stamp=read(OUT/'geometry-acceptance.json');geometry=read(OUT/'final-geometry.json')
    required={'ferramentas/rural_hand_pump/check_geometry.py','ferramentas/rare_cure_vial/check_geometry.py','ferramentas/rural_fence_stile/geometry_common.py','ferramentas/rural_fence_stile/contact_common.py','ferramentas/rural_fence_stile/planar_common.py','ferramentas/bulk_material_storage_bays/test_joints.py','ferramentas/portable_fuel_container/check_geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py'}
    if not required.issubset(stamp.get('acceptance_dependencies',{})):raise ValueError('Missing acceptance helper')
    for p,x in stamp['acceptance_dependencies'].items():
        if sha(ROOT/p)!=x:raise ValueError('Geometry checker changed '+p)
    if not stamp['passed'] or stamp['sha256']!=h or not geometry['passed'] or geometry['sha256']!=h or stamp['geometry_report_sha256']!=sha(OUT/'final-geometry.json'):raise ValueError('Geometry input/hash/report changed')
    # Reuse the immutable candidate audit; current helper hashes and all model
    # bytes match. Do not execute the same geometry pass a third time.
    resource=load('pump_publish_resources',HERE/'check_resource.py').inspect(candidate)
    if not resource['passed'] or resource['sha256']!=h:raise ValueError('Resources rejected')
    render=read(OUT/'render-manifest.json');review=read(OUT/'pixel-review.json')
    if render['status']!='complete' or render['model_sha256']!=h or render['script_sha256']!=sha(HERE/'render.py') or {r['view'] for r in render['images']}!={'hero','reverse','roof','detail'} or len(render['images'])!=4:raise ValueError('Missing actual renders')
    if review['sha256']!=h or review['captures']!=render['images'] or set(review['parent_pixels_inspected'])!={'hero','reverse','roof','detail'}:raise ValueError('Missing exact parent pixel review')
    for row in render['images']:
        p=ROOT/row['file']
        if sha(p)!=row['sha256']:raise ValueError('Capture changed')
        with Image.open(p) as image:image.load()
    if sha(ROOT/review['board'])!=review['board_sha256']:raise ValueError('Board changed')
    stats=resource['glb']['statistics'];dims=resource['scene_geometry']['dimensions']
    meta={'asset_id':ID,'label':'Bomba manual rural','sha256':h,'meshes':stats['meshes'],'triangles':stats['triangles'],'bytes':candidate.stat().st_size,'images':0,'materials':4,'dimensions_m_z_up':[dims[0],dims[2],dims[1]],'sources':[],'method':'Original local script Mixar/bpy; analytical matte materials, static solid cosmetic pump body/lever/closed spout, no pressure/water mechanism','status':'visual_resource_published_browser_acceptance_pending','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized','geometry_report':'output/rural-hand-pump/final-geometry.json','qa_dependencies':stamp['acceptance_dependencies'],'publication_negative_controls':rejected}
    builder.guard(identity)
    if '--check' in sys.argv:
        print('PUBLICATION GATES PASS, NO COPY',h);return
    if MODEL.exists() or MODEL.with_suffix('.asset.json').exists():raise FileExistsError('Existing canonical must be reconciled, never replaced implicitly')
    MODEL.parent.mkdir(exist_ok=False)
    with MODEL.open('xb') as f:f.write(candidate.read_bytes())
    with MODEL.with_suffix('.asset.json').open('x',encoding='utf8') as f:json.dump(meta,f,indent=2,ensure_ascii=False);f.write('\n')
    builder.guard(identity)
    if sha(MODEL)!=h or read(MODEL.with_suffix('.asset.json'))!=meta:raise RuntimeError('Canonical readback failed')
    print('PUBLISHED VERIFIED',MODEL,h,stats['meshes'],'meshes',stats['triangles'],'triangles')
if __name__=='__main__':main()
