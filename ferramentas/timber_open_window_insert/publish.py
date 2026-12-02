"""Publish the exact repeatable, geometry/resource-audited and reviewed static folded-open two-leaf window insert."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-open-window-insert'
MODEL=ROOT/'assets/environment_3d/timber_open_window_insert/janela_madeira_aberta.glb'
ID='timber_open_window_insert'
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
    required={'ferramentas/timber_open_window_insert/'+name for name in ('build.py','build_pair.py','check_resource.py')}
    required.update(('ferramentas/rural_fence_stile/build_all.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/fuel_station/validate.py','ferramentas/structure_completion_batch/tangent_check.py'))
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
    if {row['role'] for row in repeat.get('sources',[])}!={'diffuse','normal_opengl','roughness'}:
        raise ValueError('Three verified timber source roles required')
    for source in repeat['sources']:
        if sha(ROOT/source['path'])!=source['sha256']:
            raise ValueError('Source changed')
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
    token=guard();candidate=OUT/'staging/final-b.glb';h=sha(candidate)
    repeat=read(OUT/'repeatability.json');validate_recipe(repeat,h)
    rejected=[]
    for mutation in ('empty_dependencies','missing_builder','empty_exporter'):
        bad=copy.deepcopy(repeat)
        if mutation=='empty_dependencies':bad['dependencies']={}
        elif mutation=='missing_builder':bad['dependencies'].pop('ferramentas/timber_open_window_insert/build.py')
        else:bad['exporter']['python_sources']={}
        try:validate_recipe(bad,h)
        except ValueError:rejected.append(mutation)
        else:raise ValueError('Invalid publication contract accepted '+mutation)
    resource=load('open_window_publish_resources',HERE/'check_resource.py').inspect(candidate)
    geo=load('open_window_publish_geometry',HERE/'check_geometry.py')
    nodes=geo.g.collect(candidate)
    geometry=geo.inspect(nodes)
    negatives=geo.controls(nodes)
    if not negatives['passed']:raise ValueError('Geometry mutation controls failed')
    if not resource['passed'] or resource['sha256']!=h or not geometry['passed']:
        raise ValueError('Resource or geometry gate failed')
    render=read(OUT/'staging/render-manifest.json')
    if render['status']!='complete' or render['model_sha256']!=h or render['script_sha256']!=sha(HERE/'render.py') or {row['view'] for row in render['images']}!={'hero','reverse','roof','detail'} or len(render['images'])!=4:
        raise ValueError('Incomplete current render manifest')
    for row in render['images']:
        path=ROOT/row['file']
        if sha(path)!=row['sha256']:raise ValueError('Render bytes changed')
        with Image.open(path) as image:image.load()
    review=read(OUT/'visual-review.json')
    if review['model_sha256']!=h or review['images']!=render['images'] or review['human_approval']!='pending':
        raise ValueError('Exact pixel review evidence missing')
    qa_dependencies={p.relative_to(ROOT).as_posix():sha(p) for p in (HERE/'publish.py',HERE/'check_geometry.py',ROOT/'ferramentas/rural_fence_stile/geometry_common.py',ROOT/'ferramentas/rural_fence_stile/contact_common.py',ROOT/'ferramentas/rural_fence_stile/planar_common.py',ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py',ROOT/'ferramentas/boarded_window_insert/check_geometry.py')}
    if guard()!=token:raise ValueError('Claim changed before publication')
    if MODEL.exists() and sha(MODEL)!=h:raise ValueError('Refuse replacing published revision')
    MODEL.parent.mkdir(parents=True,exist_ok=True)
    if not MODEL.exists():
        with MODEL.open('xb') as stream:stream.write(candidate.read_bytes())
    stats=resource['glb']['statistics'];dims=resource['scene_geometry']['dimensions']
    meta={'asset_id':ID,'label':'Janela de madeira aberta','sha256':h,'meshes':stats['meshes'],'triangles':stats['triangles'],'bytes':MODEL.stat().st_size,'images':stats['decoded_images'],'dimensions_m_z_up':[dims[0],dims[2],dims[1]],'sources':repeat['sources'],'method':'Original local scripted Mixar/bpy geometry; verified timber PBR maps plus analytical dark painted frame and static mounting metal','status':'visual_resource_published_browser_acceptance_pending','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized','qa_dependencies':qa_dependencies,'publication_negative_controls':rejected}
    path=MODEL.with_suffix('.asset.json');temp=path.with_suffix('.json.candidate')
    temp.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');os.replace(temp,path)
    assert sha(MODEL)==h and read(path)['sha256']==h
    print('PUBLISHED VERIFIED',MODEL,h,stats['meshes'],'meshes',stats['triangles'],'triangles')

if __name__=='__main__':main()
