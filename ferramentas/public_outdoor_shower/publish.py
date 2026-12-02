"""Explicit audited-candidate publication; never changes a different canonical revision."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from PIL import Image

R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'output/public-outdoor-shower'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def atomic_new_or_same(path,data):
    if path.exists():
        if path.read_bytes()!=data:raise FileExistsError('Refusing different canonical revision: '+str(path))
        return
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        assert Path(tmp).read_bytes()==data
        os.rename(tmp,path)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()

def main():
    spec=importlib.util.spec_from_file_location('shower_publish_guard',T/'build.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build);build.claim()
    candidate=O/'corrected.glb';digest=sha(candidate);meta=json.loads((O/'candidate.asset.json').read_text(encoding='utf-8'))
    assert digest==meta['sha256']
    required_recipe={'build.py','build_all.py','audit_export.py','test_geometry.py'}
    missing=required_recipe-set(meta.get('recipe_hashes',{}))
    if missing:raise ValueError('Missing required recipe evidence: '+', '.join(sorted(missing)))
    required_helpers={'ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/playground_stepping_pods/test_geometry.py'}
    if not required_helpers.issubset(meta.get('dependency_hashes',{})):raise ValueError('Missing required helper evidence')
    for name,h in meta['recipe_hashes'].items():assert sha(T/name)==h,('source drift',name)
    for name,h in meta['dependency_hashes'].items():assert sha(R/name)==h,('dependency drift',name)
    resource_path=O/'publication-audit.json';geom_path=O/'publication-geometry.json'
    for script,report in [('validate_resource.py',resource_path),('test_geometry.py',geom_path)]:
        subprocess.run([sys.executable,str(T/script),str(candidate),'--report',str(report)],cwd=R,check=True)
        result=json.loads(report.read_text(encoding='utf-8'))
        assert result['passed'] is True and result['sha256']==digest,(script,'candidate proof')
    resource=json.loads(resource_path.read_text(encoding='utf-8'))
    supplemental_path=O/'publication-supplement.json'
    subprocess.run([sys.executable,str(T/'validate_presentation_geometry.py'),str(candidate),'--report',str(supplemental_path)],cwd=R,check=True)
    supplemental=json.loads(supplemental_path.read_text(encoding='utf-8'))
    assert supplemental['passed'] is True and supplemental['sha256']==digest
    assert supplemental['verification_script_sha256']==sha(T/'validate_presentation_geometry.py')
    assert set(supplemental['dependency_hashes'])==required_helpers|{'ferramentas/public_outdoor_shower/test_geometry.py'}
    for name,h in supplemental['dependency_hashes'].items():assert sha(R/name)==h,('supplement source drift',name)
    meta['supplementary_validation']={'script':'ferramentas/public_outdoor_shower/validate_presentation_geometry.py','script_sha256':sha(T/'validate_presentation_geometry.py'),'report':'output/public-outdoor-shower/publication-supplement.json','report_sha256':sha(supplemental_path),'model_sha256':digest}
    repeat=json.loads((O/'repeatability.json').read_text(encoding='utf-8'))
    assert repeat['passed'] and repeat['sha256']==digest and repeat['two_fresh_build_hashes']==[digest,digest]
    assert repeat['recipe_hashes']==meta['recipe_hashes'] and repeat['dependency_hashes']==meta['dependency_hashes']
    assert repeat['verification_script_sha256']==sha(T/'verify_repeatability.py')
    renders=json.loads((O/'renders/renders.json').read_text(encoding='utf-8'))
    names=[x['view'] for x in renders]
    assert len(names)==4 and len(set(names))==4 and set(names)=={'geral','oposto','elevado','junta'}
    for image in renders:
        assert image['glb_sha256']==digest and image['render_script_sha256']==sha(T/'render.py')
        p=R/image['path'];assert sha(p)==image['sha256']
        with Image.open(p) as decoded:decoded.load();assert decoded.size==(1000,1000)
    visual=json.loads((O/'visual-inspection.json').read_text(encoding='utf-8'))
    assert visual['agent_inspection_completed'] and visual['model_sha256']==digest
    assert visual['render_hashes']=={x['view']:x['sha256'] for x in renders}
    for source in meta['sources']:assert sha(R/source['path'])==source['sha256']
    assert len(resource['geometry_evidence']['instances'])==meta['meshes']
    assert sum(p['triangles'] for p in resource['primitives'])==meta['triangles']
    assert resource['geometry_evidence']['bounds']==meta['bounds_gltf_y_up']
    baseline=json.loads((O/'protected-baseline.json').read_text(encoding='utf-8'));preserved=[]
    for name,before in baseline.items():
        current=sha(R/name);preserved.append({'path':name,'before_sha256':before,'current_sha256':current,'unchanged':before==current})
    report={'scope':'Twenty-eight explicitly protected previous models, not all concurrent productions','unchanged':sum(x['unchanged'] for x in preserved),'total':len(preserved),'entries':preserved}
    (O/'preservation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    assert report['total']==28 and report['unchanged']==28,'Protected model changed; inspect before publication'
    build.claim();raw=candidate.read_bytes();assert hashlib.sha256(raw).hexdigest()==digest
    target=R/'assets/environment_3d/public_outdoor_shower/ducha_externa_dupla.glb';target.parent.mkdir(parents=True,exist_ok=True)
    meta.update(file=target.name,status='published_for_visual_review_not_engine_integrated',aesthetic_acceptance='pending_user_review',printed_text='none')
    atomic_new_or_same(target,raw);atomic_new_or_same(target.with_suffix('.asset.json'),(json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    assert sha(target)==digest
    print('PUBLISHED',target,digest,meta['meshes'],'meshes',meta['triangles'],'triangles; preserved',report['unchanged'],'/',report['total'])

if __name__=='__main__':main()
