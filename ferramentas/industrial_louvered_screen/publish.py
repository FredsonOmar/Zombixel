"""Publish exact owned panel after all persisted resource and pixel gates."""
import hashlib,json,copy
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-louvered-screen';REV=OUT/'rebuilds/final-parent';ASSETS=ROOT/'assets/environment_3d/industrial_louvered_screen'
REQUIRED={str(Path('ferramentas/industrial_louvered_screen')/n).replace('\\','/') for n in ['build.py','ownership.json','contract.json','make_contract.py','audit.py','complete_audit.py','render.py','repeat.py']}|{'ferramentas/workshop_service_batch/build.py','ferramentas/build_ak47_classic.py','ferramentas/industrial_cantilever_rack/audit.py','ferramentas/industrial_cylinder_storage_cage/geometry.py','ferramentas/workshop_interior/test_assets.py'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def gate(claim=None,receipt=None):
 claim=read(HERE/'ownership.json') if claim is None else claim;receipt=read(REV/'receipt.json') if receipt is None else receipt
 if claim.get('asset_id')!='industrial_louvered_screen' or claim.get('owner')!='workshop-shed-continuous-louvered-screen':raise ValueError('Foreign owner')
 if not receipt['passed'] or len(receipt['runs'])!=4 or any(r['exit_code']!=0 for r in receipt['runs']):raise ValueError('Incomplete receipt')
 if len(receipt['snapshots'])!=3 or not receipt['snapshots'][0]==receipt['snapshots'][1]==receipt['snapshots'][2]:raise ValueError('Recipe drift')
 for snapshot in receipt['snapshots']:
  if set(snapshot)!=REQUIRED:raise ValueError('Missing recipe inputs')
  for p,h in snapshot.items():
   if sha(ROOT/p)!=h:raise ValueError('Changed recipe '+p)
 digest=receipt['models'][0]['sha256'];model=ROOT/receipt['models'][0]['path']
 for row in receipt['models']:
  if sha(ROOT/row['path'])!=digest:raise ValueError('Nonidentical models')
 for n in (1,2):
  audit=read(REV/str(n)/'audit.json')
  if not audit['passed'] or audit['errors'] or audit['sha256']!=digest or not all(v['passed'] for v in audit['checks']) or not all(audit['supplement_controls'].values()):raise ValueError('Incomplete audit')
 folder=OUT/'render-final';manifest=read(folder/'manifest.json')
 if manifest['sha256']!=digest or manifest['recipe_sha256']!=sha(HERE/'render.py') or {r['name'] for r in manifest['images']}!={'geral','verso','encaixe'}:raise ValueError('Incomplete renders')
 for row in manifest['images']:
  p=ROOT/row['file']
  if sha(p)!=row['sha256']:raise ValueError('Render hash')
  with Image.open(p) as im:im.load();assert im.size==(1200,1000)
 pixel=read(OUT/'parent-pixel-review.json')
 if pixel['sha256']!=digest or not pixel['all_three_inspected']:raise ValueError('Pixel review pending')
 return model,digest

def main():
 bad=read(HERE/'ownership.json');bad['owner']='foreign'
 try:gate(claim=bad)
 except ValueError:pass
 else:raise AssertionError('Owner accepted')
 for missing in [None,'ferramentas/industrial_louvered_screen/complete_audit.py']:
  bad=read(REV/'receipt.json')
  if missing is None:bad['snapshots']=[{}, {}, {}]
  else:
   for snap in bad['snapshots']:snap.pop(missing)
  try:gate(receipt=bad)
  except ValueError:pass
  else:raise AssertionError('Incomplete recipe accepted')
 model,digest=gate();target=ASSETS/'painel_venezianas.glb';side=target.with_suffix('.asset.json')
 if ASSETS.exists() or ASSETS.is_symlink() or (OUT/'publication.json').exists():raise FileExistsError('Existing canonical')
 ASSETS.mkdir(parents=True,exist_ok=False)
 for source,dest in [(model,target),(model.with_suffix('.asset.json'),side)]:
  with dest.open('xb') as f:f.write(source.read_bytes())
 if sha(target)!=digest:raise RuntimeError('Readback failed')
 receipt={'passed':True,'id':'industrial_louvered_screen','sha256':digest,'outputs':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in [target,side]],'receipt_sha256':sha(REV/'receipt.json'),'render_manifest_sha256':sha(OUT/'render-final/manifest.json'),'pixel_review_sha256':sha(OUT/'parent-pixel-review.json'),'publisher_sha256':sha(Path(__file__)),'controls':['foreign owner','empty recipe','missing complete observer']}
 with (OUT/'publication.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
 print(json.dumps(receipt))
if __name__=='__main__':main()
