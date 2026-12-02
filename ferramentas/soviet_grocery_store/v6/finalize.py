"""Freeze the reference-sign delivery without changing earlier versions."""
from pathlib import Path
import hashlib
import json
import shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v6-reference-sign'
MODEL=BASE/'candidate-b/soviet_grocery_store_v6.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
checks=json.loads((BASE/'preservation.json').read_text())
repeat=json.loads((BASE/'repeatability.json').read_text())
render=json.loads((BASE/'renders-final/render-manifest.json').read_text())
browser=json.loads((BASE/'review/browser-validation.json').read_text())
sign=json.loads((BASE/'raw-b/sign-source.json').read_text(encoding='utf-8'))
assert sha(MODEL)==meta['sha256']==checks['sha256']==render['sha256']==repeat['first_sha256']==repeat['second_sha256']
assert checks['passed'] and repeat['byte_identical'] and sign['text']==meta['text']=='ПРОДУКТЫ'
assert all(x['sha256']==sha(MODEL) and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
for view in render['images']:
    p=BASE/'renders-final'/view['image'];assert sha(p)==view['image_sha256']
    with Image.open(p) as image:image.load()
claim_path=HERE.parent/'ownership.json';claim=json.loads(claim_path.read_text(encoding='utf-8'))
assert claim['asset_id']=='soviet_grocery_store' and claim['status']=='staged_for_review'
old=claim.get('pending_component_revision',{})
assert old.get('sha256')=='27a815fd0dc52d61be28c053dc49b4b0a4ed93da0bc7396ff984adeff11b1544'
claim['previous_pending_component_revision']=old
claim['pending_component_revision']={'id':'v6-reference-sign','path':MODEL.relative_to(ROOT).as_posix(),'sha256':sha(MODEL),'text':'ПРОДУКТЫ','scope':'Only reference sign lettering; explicit Cyrillic override for this asset','visual_acceptance':'pending'}
claim_path.write_text(json.dumps(claim,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
recipe=BASE/'recipe-final';recipe.mkdir(exist_ok=False)
for p in HERE.iterdir():
    if p.is_file():shutil.copy2(p,recipe/p.name)
receipt={'model':MODEL.relative_to(ROOT).as_posix(),'sha256':sha(MODEL),'text':meta['text'],'sign_source':sign,'tests_passed':checks['tests'],'unrelated_components_and_images_exact':checks['all_unrelated_components_attributes_exact'] and checks['all_images_preserved'],'rebuild_byte_identical':repeat['byte_identical'],'render_manifest':'renders-final/render-manifest.json','browser_validation':'review/browser-validation.json','launcher':'Revisar mercearia letreiro referencia.vbs','human_visual_acceptance':'pending','engine_integration':False,'prior_versions_preserved':True,'language_exception':'The user explicitly requested the original Cyrillic reference sign; English remains the default for unrelated structures.','typeface_limit':'Fitted local condensed bold font and extruded geometry approximate the photo; no exact typeface identity or photographic equality claimed.'}
(BASE/'delivery-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False))
