"""Publish only this exact owned, audited and inspected static platform."""
import hashlib,json,os
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-maintenance-platform'
ASSETS=ROOT/'assets/environment_3d/industrial_maintenance_platform';REV=OUT/'rebuilds/final-parent-01'
REQUIRED={'ferramentas/industrial_maintenance_platform/'+n for n in ['build.py','audit_specific.py','audit_interfaces.py','audit_nominal.py','render_staging.py','ownership.json','finalize.py']}|{'ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py','ferramentas/workshop_interior/test_assets.py','ferramentas/industrial_cylinder_storage_cage/geometry.py'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def gate(claim=None,receipt=None):
 claim=read(HERE/'ownership.json') if claim is None else claim;receipt=read(REV/'receipt.json') if receipt is None else receipt
 if claim.get('asset_id')!='industrial_maintenance_platform' or claim.get('owner')!='workshop-shed-continuous-maintenance-platform':raise ValueError('Foreign owner')
 if not receipt['passed'] or len(receipt['runs'])!=8 or any(r['exit_code']!=0 for r in receipt['runs']):raise ValueError('Incomplete execution receipt')
 for phase in ['before','between','after']:
  snapshot=receipt['snapshots'][phase]
  if set(snapshot)!=REQUIRED:raise ValueError('Missing or unexpected recipe dependency')
  for path,digest in snapshot.items():
   if sha(ROOT/path)!=digest:raise ValueError('Dependency changed: '+path)
 model=ROOT/receipt['models'][0]['path'];digest=sha(model)
 if any(sha(ROOT/row['path'])!=digest for row in receipt['models']):raise ValueError('Rebuild not identical')
 for i in (1,2):
  for name in ['resources','interfaces','nominal']:
   report=read(REV/str(i)/(name+'.json'))
   if not report['passed'] or report['sha256']!=digest:raise ValueError('Failed or stale audit')
 folder=OUT/'renders/revision-01-corrected';renders=read(folder/'manifest.json')
 if renders['sha256']!=digest or renders['recipe_sha256']!=sha(HERE/'render_staging.py'):raise ValueError('Stale renders')
 if set(renders['images'])!={'geral.png','verso.png','transicao.png'}:raise ValueError('Incomplete views')
 for name,d in renders['images'].items():
  p=folder/name
  if sha(p)!=d:raise ValueError('Render changed')
  with Image.open(p) as im:im.load();assert im.size==(1100,850)
 review=read(OUT/'parent-pixel-review.json')
 if review['sha256']!=digest or not review['all_three_views_inspected']:raise ValueError('Inspection pending')
 return model,digest

def main():
 receipt=read(REV/'receipt.json');bad=read(HERE/'ownership.json');bad['owner']='foreign'
 try:gate(claim=bad)
 except ValueError:pass
 else:raise AssertionError('Foreign owner accepted')
 for variant in [{}, {k:v for k,v in receipt['snapshots']['after'].items() if not k.endswith('audit_nominal.py')}]:
  altered=json.loads(json.dumps(receipt));altered['snapshots']['after']=variant
  try:gate(receipt=altered)
  except ValueError:pass
  else:raise AssertionError('Incomplete recipe accepted')
 model,digest=gate();target=ASSETS/'plataforma_manutencao.glb';side=target.with_suffix('.asset.json')
 if ASSETS.is_symlink() or target.exists() or side.exists():raise FileExistsError('Existing canonical or linked root')
 ASSETS.mkdir(parents=True,exist_ok=True)
 for source,dest in [(model,target),(model.with_suffix('.asset.json'),side)]:
  with dest.open('xb') as f:f.write(source.read_bytes())
 if sha(target)!=digest:raise RuntimeError('Published bytes disagree')
 result={'passed':True,'sha256':digest,'receipt_sha256':sha(REV/'receipt.json'),'render_manifest_sha256':sha(OUT/'renders/revision-01-corrected/manifest.json'),'pixel_review_sha256':sha(OUT/'parent-pixel-review.json'),'outputs':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in [target,side]],'controls':['foreign owner rejected','empty dependencies rejected','missing nominal observer rejected'],'publisher_sha256':sha(Path(__file__))}
 with (OUT/'publication.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
 print(json.dumps(result))
if __name__=='__main__':main()
