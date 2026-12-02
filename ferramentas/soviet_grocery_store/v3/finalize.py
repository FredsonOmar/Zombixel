"""Bind current review evidence without promoting/replacing any canonical asset."""
from pathlib import Path
import hashlib
import json
import shutil
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'
MODEL=BASE/'model-r3/soviet_grocery_store_v3.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
checks=json.loads((BASE/'focused-validation-final.json').read_text())
browser=json.loads((BASE/'review/browser-validation.json').read_text())
render=json.loads((BASE/'renders-final/render-manifest.json').read_text())
boards=json.loads((BASE/'boards/board-receipt.json').read_text())
repeat=json.loads((BASE/'repeatability-diagnosis.json').read_text())
assert checks['all_passed']
assert sha(MODEL)==meta['sha256']==render['sha256']==boards['model_sha256']
assert all(x['sha256']==sha(MODEL) and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
assert repeat['exact_oriented_triangle_corner_attributes_equal'] and repeat['embedded_image_bytes_equal']
for view in render['images']:assert sha(BASE/'renders-final'/view['image'])==view['image_sha256']
for board in boards['boards']:assert sha(ROOT/board['path'])==board['sha256']
assert sha(ROOT/'assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb')=='883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8'
# Ownership data may contain private reservation values. Never print its payload.
claim_path=ROOT/'ferramentas/soviet_grocery_store/ownership.json'
claim=json.loads(claim_path.read_text(encoding='utf-8'))
if claim.get('asset_id')!='soviet_grocery_store' or claim.get('status')!='staged_for_review':raise RuntimeError('Claim drift')
if claim.get('candidate_sha256') not in ('883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8',sha(MODEL)):raise RuntimeError('Foreign candidate drift')
claim['candidate_path']=MODEL.relative_to(ROOT).as_posix();claim['candidate_sha256']=sha(MODEL)
claim['human_visual_acceptance']='pending';claim['previous_candidate_reference_match']='rejected_by_user'
claim_path.write_text(json.dumps(claim,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Keep a complete current recipe snapshot; prior failed attempts' incomplete recipe
# preservation is disclosed separately and not retroactively reconstructed.
recipe=BASE/'recipe-final'
recipe.mkdir(exist_ok=False)
files=[]
for name in ('build.py','make_maps.py','revision.json'):
    source=ROOT/'ferramentas/soviet_grocery_store/v3'/name
    shutil.copy2(source,recipe/name)
    files.append({'path':source.relative_to(ROOT).as_posix(),'sha256':sha(source)})
receipt={'model':MODEL.relative_to(ROOT).as_posix(),'sha256':sha(MODEL),'checks_passed':len(checks['checks']),'recipe':files,'browser_validation':'review/browser-validation.json','render_manifest':'renders-final/render-manifest.json','board_receipt':'boards/board-receipt.json','repeatability_diagnosis':'repeatability-diagnosis.json','byte_identical_rebuild':False,'canonical_v2_preserved':True,'current_candidate_visual_acceptance':'pending','canonical_publication':False,'engine_integration':False,'limitations':'Shape/proportion study only. Procedural peeling still uniform/large; simplified door/glass/fittings. Not photographic likeness.'}
(BASE/'delivery-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt))
