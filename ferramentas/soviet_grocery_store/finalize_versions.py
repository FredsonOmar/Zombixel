import hashlib
import json
import shutil
from pathlib import Path

root=Path.cwd()
review=root/'output/soviet-grocery-store'
asset=root/'assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb'
version=review/'versions/v2'
version.mkdir(parents=True,exist_ok=True)
shutil.copy2(asset,version/asset.name)
shutil.copy2(asset.with_suffix('.asset.json'),version/asset.with_suffix('.asset.json').name)
for image in (review/'renders').glob('*.png'):
    shutil.copy2(image,version/image.name)
sha=hashlib.sha256(asset.read_bytes()).hexdigest()
receipt={
    'version':'v2',
    'candidate':asset.relative_to(root).as_posix(),
    'sha256':sha,
    'reason':'Move the generic sign above display-window lintels after reviewing v1.',
    'human_visual_acceptance':'pending',
}
(version/'version.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
claim_path=root/'ferramentas/soviet_grocery_store/ownership.json'
claim=json.loads(claim_path.read_text(encoding='utf-8'))
claim['status']='staged_for_review'
claim['candidate_path']=asset.relative_to(root).as_posix()
claim['candidate_sha256']=sha
claim_path.write_text(json.dumps(claim,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
old=review/'versions/v1/soviet_grocery_store.glb'
old_sha=hashlib.sha256(old.read_bytes()).hexdigest()
print(json.dumps({'v1_sha256':old_sha,'v2_sha256':sha,'v1_preserved':old_sha!=sha,'v2_render_count':len(list(version.glob('*.png'))),'ownership_status':claim['status']},ensure_ascii=False))
