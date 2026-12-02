"""Publish revision 03 in a fresh stem; never overwrite the retained 30-floor GLB."""
from pathlib import Path
import hashlib,json,os,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'ferramentas/commercial_office_tower';OUT=ROOT/'output/commercial-office-tower/revision-03'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if claim['owner']!='commercial-tower-20261117-current' or claim['asset_id']!='commercial_office_tower' or claim['state']!='delivered':raise RuntimeError('Foreign/unavailable production claim')
    old=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial.glb'
    assert sha(old)=='b6800fbbfb2672258751d52b0b1ad387f7e0e788babb09496b27ef0a548b7186'
    source=ROOT/'output/commercial-office-tower/staging/v3-a/commercial_office_tower.glb'
    repeat=ROOT/'output/commercial-office-tower/staging/v3-b-repeat/commercial_office_tower.glb'
    meta=json.loads(source.with_name('inventory.json').read_text(encoding='utf8'));expected=meta['sha256']
    assert sha(source)==expected==sha(repeat)
    assert meta['floor_count']==10 and meta['roof_elevation']==38.4
    resources=json.loads((OUT/'resources-final.json').read_text(encoding='utf8'))
    assert len(resources['assets'])==2 and all(not a['errors'] and not a['warnings'] for a in resources['assets'])
    qa=json.loads((OUT/'qa-stage-final/report.json').read_text(encoding='utf8'));assert qa['sha256']==expected
    geometry=qa['results'][0]['geometry'];assert not geometry['failures'] and all(geometry['negative_controls'].values())
    assert all(r['listener_closed'] for r in qa['results'][1:])
    log=(OUT/'tests-final.log').read_text(encoding='utf8');assert 'Ran 13 tests' in log and '\nOK' in log and 'FAILED' not in log
    target=old.with_name('edificio_comercial_10_andares.glb');stem=target.stem
    assert not any(p.name.startswith(stem+'.') for p in target.parent.iterdir())
    recipe=OUT/'source-final';recipe.mkdir(exist_ok=False)
    files=[HERE/'build_v3.py',HERE/'facade_v3.py',HERE/'build_v2.py']
    for path in files:shutil.copy2(path,recipe/path.name)
    meta.update({'model_path':str(target),'authoring_source':str(source.with_suffix('.blend')),'source_builder':'ferramentas/commercial_office_tower/build_v3.py','triangles':meta['triangles_unique'],'human_appearance_approved':False,'campaign_integrated':False})
    os.link(source,target);assert sha(target)==expected
    metadata=target.with_suffix('.asset.json');metadata.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    report={'asset_id':'commercial_office_tower','revision_id':'03','model':str(target),'sha256':sha(target),'bytes':target.stat().st_size,'metadata':str(metadata),'retained_30_floor_model':str(old),'retained_30_floor_sha256':sha(old),'repeat_sha256':sha(repeat),'recipe':{str(p):sha(p) for p in files},'source_blend':str(source.with_suffix('.blend')),'source_blend_sha256':sha(source.with_suffix('.blend')),'tests':'tests-final.log','resources':'resources-final.json','browser_stage':'qa-stage-final/report.json','human_appearance_approved':False,'gameplay_integrated':False,'canonical_launcher_check':'pending'}
    (OUT/'publication.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
