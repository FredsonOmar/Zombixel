"""Sign-focused capture; same lighting as previous grocery revisions."""
from pathlib import Path
import os
import hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v6-reference-sign'",
 "MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()":"MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'candidate-b/soviet_grocery_store_v6.glb'))).resolve()",
 "DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()":"DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()",
 "    capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)":"    if os.environ.get('GROCERY_SIGN_CLOSE_ONLY')!='1':capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)",
 "report={'model':":"scene.render.resolution_x=1600;scene.render.resolution_y=750\ncapture('sign-close',(0,-11.5,4.25),(2.77,-3.55,3.975),65,auto=False)\nreport={'model':",
 "'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()":"'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'base_renderer_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()",
}
for a,b in changes.items():
    if text.count(a)!=1:raise RuntimeError('Renderer anchor changed: '+a)
    text=text.replace(a,b)
# Evaluates only inspected project-owned source, with literal scoped overrides.
exec(compile(text,str(SOURCE),'exec'),globals())
