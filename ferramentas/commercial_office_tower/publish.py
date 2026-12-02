"""Publish only the verified tower bytes; reject collisions/foreign ownership."""
from pathlib import Path
import hashlib,json,os,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/commercial-office-tower'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    own=json.loads((ROOT/'ferramentas/commercial_office_tower/ownership.json').read_text(encoding='utf8'))
    if own['owner']!='commercial-tower-20261117-current' or own['state']!='reserved':raise RuntimeError('Claim not owned/reserved')
    source=OUT/'staging/v2-g/commercial_office_tower.glb';meta=json.loads(source.with_name('inventory.json').read_text(encoding='utf8'))
    expected=meta['sha256'];assert sha(source)==expected==sha(OUT/'staging/v2-h-repeat/commercial_office_tower.glb')
    resource=json.loads((OUT/'resource-final.json').read_text(encoding='utf8'))
    assert len(resource['assets'])==2 and all(not x['errors'] and not x['warnings'] for x in resource['assets'])
    browser=json.loads((OUT/'browser-qa-02/report.json').read_text(encoding='utf8'));assert browser['sha256']==expected
    images={view:OUT/'browser-qa-02'/(view+'.png') for view in ('overview','entrance','lobby','office','stairs','roof')}
    assert all(p.is_file() for p in images.values())
    target=ROOT/'assets/environment_3d/commercial_office_tower';target.mkdir(exist_ok=False)
    model=target/'edificio_comercial.glb';os.link(source,model)
    assert sha(model)==expected
    meta.update({'model_path':str(model),'authoring_source':str(source.with_suffix('.blend')),'source_builder':'ferramentas/commercial_office_tower/build_v2.py','triangles':meta['triangles_unique'],'human_appearance_approved':False,'campaign_integrated':False})
    metadata=model.with_suffix('.asset.json');metadata.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    # Snapshot exact geometry recipe, not mutable production/QA metadata.
    recipe=OUT/'source-final';recipe.mkdir(exist_ok=False)
    builder=ROOT/'ferramentas/commercial_office_tower/build_v2.py';shutil.copy2(builder,recipe/builder.name)
    receipt={'asset_id':'commercial_office_tower','sha256':expected,'model':str(model),'metadata':str(metadata),'source_blend':str(source.with_suffix('.blend')),'source_builder':str(builder),'source_sha256':sha(builder),'mixar_exe_sha256':sha(Path('C:/Program Files/Mixar/mixar.exe')),'repeat_model_sha256':sha(OUT/'staging/v2-h-repeat/commercial_office_tower.glb'),'preview_images':{k:{'path':str(p),'sha256':sha(p)} for k,p in images.items()},'resources':'resource-final.json','browser_qa':'browser-qa-02/report.json','technical_status':'offline resource/browser gates passed; canonical launcher recheck pending','human_appearance_approval':False,'gameplay_integrated':False,'godot_import':'not run; central STOP preserved'}
    (OUT/'publication.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'model':str(model),'sha256':sha(model),'bytes':model.stat().st_size,'metadata':str(metadata)},ensure_ascii=False))
if __name__=='__main__':main()
