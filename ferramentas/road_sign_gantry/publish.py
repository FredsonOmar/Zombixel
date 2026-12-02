"""Publish this inspected gantry revision only after all staging gates."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import tempfile
from PIL import Image

R=Path(__file__).resolve().parents[2]
T=Path(__file__).resolve().parent
O=R/'output/road-sign-gantry'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def atomic_new_or_same(path,data):
    if path.exists():
        if path.read_bytes()!=data:raise FileExistsError('Refusing different published revision: '+str(path))
        return
    fd,temporary=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        if Path(temporary).read_bytes()!=data:raise ValueError('Temporary file verification failed')
        # Windows rename refuses replacement if another publisher created it.
        os.rename(temporary,path)
    finally:
        if Path(temporary).exists():Path(temporary).unlink()

def main():
    build=load('gantry_publication_guard',T/'build.py');build.claim()
    model=O/'corrected.glb';digest=sha(model)
    meta=json.loads((O/'candidate.asset.json').read_text(encoding='utf-8'))
    assert meta['sha256']==digest
    for name,expected in meta['recipe_hashes'].items():assert sha(T/name)==expected,(name,'recipe changed')
    resource=load('gantry_publication_audit',R/'ferramentas/roadside_return_point/audit.py').RoadAudit(model).run()
    assert resource['status']=='PASS' and not resource['errors'] and not resource['warnings']
    (O/'publication-audit.json').write_text(json.dumps(resource,indent=2)+'\n',encoding='utf-8')
    load('gantry_publication_geometry',T/'test_geometry.py').main()
    load('gantry_publication_connections',T/'validate_connections.py').main()
    for name in ['geometry-check.json','repeatability.json','connection-check.json']:
        evidence=json.loads((O/name).read_text(encoding='utf-8'))
        assert evidence['status']=='PASS' and evidence['model_sha256']==digest
    repeat=json.loads((O/'repeatability.json').read_text(encoding='utf-8'))
    assert repeat['two_fresh_build_hashes']==[digest,digest] and repeat['recipe_hashes']==meta['recipe_hashes']
    records=json.loads((O/'renders/renders.json').read_text(encoding='utf-8'))
    assert len(records)==4 and {r['view'] for r in records}=={'geral','oposto','elevado','junta'}
    for record in records:
        assert record['glb_sha256']==digest and record['render_script_sha256']==sha(T/'render.py')
        image_path=R/record['path'];assert sha(image_path)==record['sha256']
        with Image.open(image_path) as image:
            image.load();assert image.size==(1000,1000)
    visual=json.loads((O/'visual-inspection.json').read_text(encoding='utf-8'))
    assert visual['model_sha256']==digest and visual['agent_inspection_completed']
    assert visual['render_hashes']=={r['view']:r['sha256'] for r in records}
    for source in meta['sources']:assert sha(R/source['path'])==source['sha256']
    assert meta['meshes']==len(resource['geometry_evidence']['instances'])
    assert meta['triangles']==sum(p['triangles'] for p in resource['primitives'])
    assert meta['bounds_gltf_y_up']==resource['geometry_evidence']['bounds']
    preservation=[]
    for relative,expected in json.loads((O/'protected-baseline.json').read_text()).items():
        actual=sha(R/relative);preservation.append({'path':relative,'sha256':actual,'unchanged':actual==expected})
    assert len(preservation)==11 and all(p['unchanged'] for p in preservation)
    (O/'preservation.json').write_text(json.dumps(preservation,indent=2)+'\n',encoding='utf-8')
    build.claim();raw=model.read_bytes();assert hashlib.sha256(raw).hexdigest()==digest
    target=R/'assets/environment_3d/road_sign_gantry/portico_sinalizacao.glb';target.parent.mkdir(parents=True,exist_ok=True)
    meta.update(file=target.name,status='published_for_visual_review_not_engine_integrated',aesthetic_acceptance='pending_user_review',printed_text_language='English',printed_labels=['TOWN CENTER','INDUSTRIAL AREA'])
    atomic_new_or_same(target,raw)
    atomic_new_or_same(target.with_suffix('.asset.json'),(json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    assert sha(target)==digest
    print('PUBLISHED',target,digest,meta['meshes'],'meshes',meta['triangles'],'triangles; 11 previous models unchanged')

if __name__=='__main__':main()
