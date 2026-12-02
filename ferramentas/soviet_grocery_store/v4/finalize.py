"""Verify every review artifact and freeze current recipe, without promotion."""
from pathlib import Path
import hashlib
import json
import shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v4-localized-finish'
MODEL=BASE/'candidate-d/soviet_grocery_store_v4.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BASELINE='8290b52a9887afd829a2d6bce9b0d9447b5a5e3d685e0c38c94e62a55f4763e3'
EXPECTED='f48b55b60dfa3d35284121b7afe946a0881e625dbec41cbb86ae37c7055fbc0d'
assert sha(MODEL)==EXPECTED
checks=json.loads((BASE/'focused-validation-final.json').read_text())
repeat=json.loads((BASE/'repeatability-final.json').read_text())
browser=json.loads((BASE/'review/browser-validation.json').read_text())
render=json.loads((BASE/'renders-final/render-manifest.json').read_text())
boards=json.loads((BASE/'boards/board-receipt.json').read_text())
assert checks['passed'] and checks['sha256']==EXPECTED
assert repeat['byte_identical'] and repeat['first_sha256']==repeat['second_sha256']==EXPECTED
assert render['sha256']==boards['candidate_sha256']==EXPECTED
assert all(x['sha256']==EXPECTED and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
for item in render['images']:
    path=BASE/'renders-final'/item['image'];assert sha(path)==item['image_sha256']
    with Image.open(path) as im:im.load()
for item in boards['boards']:
    path=ROOT/item['path'];assert sha(path)==item['sha256']
    with Image.open(path) as im:im.load()
for p in (BASE/'review').glob('browser-*.png'):
    with Image.open(p) as im:im.load()
source=ROOT/'output/soviet-grocery-store/v3-reference-study/model-r3/soviet_grocery_store_v3.glb'
assert sha(source)==BASELINE
assert sha(ROOT/'assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb')=='883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8'
claim_path=HERE.parent/'ownership.json'
claim=json.loads(claim_path.read_text(encoding='utf-8'))
if claim.get('asset_id')!='soviet_grocery_store' or claim.get('candidate_sha256')!=BASELINE or claim.get('status')!='staged_for_review':raise RuntimeError('Geometry-baseline ownership changed')
# Retain the existing baseline binding so a legitimate repeat build remains valid.
# Surface candidate is a separate pending derivative, not accepted canonical art.
claim['pending_surface_revision']={'id':'v4','path':MODEL.relative_to(ROOT).as_posix(),'sha256':EXPECTED,'visual_acceptance':'pending','canonical_publication':False}
claim_path.write_text(json.dumps(claim,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
recipe=BASE/'recipe-final'
recipe.mkdir(exist_ok=False)
files=[]
for p in sorted(HERE.glob('*')):
    if p.is_file():
        shutil.copy2(p,recipe/p.name)
        files.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
receipt={'model':MODEL.relative_to(ROOT).as_posix(),'sha256':EXPECTED,'baseline_sha256':BASELINE,'tests_passed':checks['tests'],'changed_images':checks['preservation']['changed_image_names'],'exact_preserved_bufferViews':checks['preservation']['exact_preserved_view_count'],'geometry_attributes_material_assignments_preserved':True,'rebuild_byte_identical':True,'recipe':files,'render_manifest':'renders-final/render-manifest.json','board_receipt':'boards/board-receipt.json','browser_validation':'review/browser-validation.json','launcher':'Revisar mercearia v4.vbs','human_visual_acceptance':'pending','canonical_publication':False,'engine_integration':False,'general_regression':'Running separately via existing runner; no final result claimed.','project_root':str(ROOT),'limitations':'Procedural approximation, simplified unchanged door/glazing/grille and scrawl; shared surfaces affected. Not photographic identity.'}
(BASE/'delivery-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False))
