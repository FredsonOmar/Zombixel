"""Publish the first material-realism pass as a separate retained revision."""
from pathlib import Path
import hashlib,json,os,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-04'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    own=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    assert own['asset_id']=='commercial_office_tower' and own['owner']=='commercial-tower-20261117-current' and own['state']=='delivered'
    candidate=OUT/'candidate-b/edificio_comercial_realismo.glb';meta=json.loads(candidate.with_suffix('.asset.json').read_text(encoding='utf8'))
    assert sha(candidate)==meta['sha256']==sha(OUT/'candidate-c-repeat/edificio_comercial_realismo.glb')
    resources=json.loads((OUT/'resources-final.json').read_text(encoding='utf8'));assert len(resources['assets'])==2 and all(not a['errors'] and not a['warnings'] for a in resources['assets'])
    tests=(OUT/'tests-final-02.log').read_text(encoding='utf8');assert 'Ran 8 tests' in tests and '\nOK' in tests and 'FAILED' not in tests
    qa=json.loads((OUT/'qa-final-close/report.json').read_text(encoding='utf8'));assert qa['sha256']==meta['sha256'];assert all(x['listener_closed'] for x in qa['results'][1:])
    target=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_acabamento04.glb'
    assert not any(p.name.startswith(target.stem+'.') for p in target.parent.iterdir())
    sources=OUT/'source-final';sources.mkdir(exist_ok=False)
    for name in ('build_v4.py','test_material_v4.py','render_v4.py'):
        path=HERE/name;shutil.copy2(path,sources/name)
    os.link(candidate,target);assert sha(target)==meta['sha256']
    meta['model_path']=str(target);meta['visual_scope']='First local improvement to exterior coatings/glass; full photorealism remains unresolved, not approved'
    target.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    report={'revision_id':'04','sha256':sha(target),'model':str(target),'metadata':str(target.with_suffix('.asset.json')),'recipe':{str(HERE/n):sha(HERE/n) for n in ('build_v4.py','test_material_v4.py')},'candidate':str(candidate),'repeat_sha256':sha(OUT/'candidate-c-repeat/edificio_comercial_realismo.glb'),'full_photorealism_achieved':False,'human_appearance_approved':False,'gameplay_integrated':False,'source_geometry_unchanged':True,'canonical_launcher':'pending recheck'}
    (OUT/'publication.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
