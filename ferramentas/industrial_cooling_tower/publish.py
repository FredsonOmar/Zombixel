"""Publish only a staged candidate with matching local verification evidence."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; out=ROOT/'output/industrial-cooling-tower'; dest=ROOT/'assets/environment_3d/industrial_cooling_tower'; source=out/'candidate.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
claim=json.loads((ROOT/'ferramentas/industrial_cooling_tower/ownership.json').read_text(encoding='utf8')); assert claim['owner']=='fountain-follow-on-cooling-tower' and claim['model']=='assets/environment_3d/industrial_cooling_tower/torre_resfriamento.glb'
h=sha(source); resource=json.loads((out/'resource-report.json').read_text()); geom=json.loads((out/'geometry-report.json').read_text()); render=json.loads((out/'render-report.json').read_text()); negative=json.loads((out/'geometry-negative-controls.json').read_text())
assert h==sha(out/'first-build.glb')==resource['sha256']==geom['sha256']==render['source_sha256']; assert resource['status']=='pass' and geom['ok']; assert all(v['rejected'] for v in negative.values()); assert set(render['images'])=={'entire','opposite','top','detail'}
for n,v in render['images'].items(): assert sha(out/(n+'.png'))==v
assert 'Ran 13 tests' in (out/'resource-negative-controls.log').read_text() and '\nOK' in (out/'resource-negative-controls.log').read_text()
dest.mkdir(parents=True,exist_ok=True); model=dest/'torre_resfriamento.glb'; meta=model.with_suffix('.asset.json'); assert not model.exists() and not meta.exists(), 'Refusing to overwrite existing canonical'
metadata={'label':'Torre industrial de resfriamento','sha256':h,'meshes':resource['meshes'],'triangles':resource['tangent_audit']['triangles'],'provenance':{'method':'Original local script-authored geometry using Mixar/bpy','sources':json.loads((out/'sources.json').read_text(encoding='utf8'))},'limitations':['Artistic scale; no engineering or cooling-system claim.','Not imported in engine or integrated; human appearance approval pending.']}
shutil.copyfile(source,model); assert sha(model)==h; meta.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('PUBLISHED',model,h)
