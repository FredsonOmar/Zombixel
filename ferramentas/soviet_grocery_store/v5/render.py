"""Same scene/light and exact old camera for localized blue-scrawl removal."""
from pathlib import Path
import os
import hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v5-no-blue'",
 "MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()":"MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'candidate/soviet_grocery_store_v5.glb'))).resolve()",
 "DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()":"DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders'))).resolve()",
 "    capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)":"    if os.environ.get('GROCERY_CLOSE_ONLY')!='1':capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)",
 "report={'model':":"scene.render.resolution_x=1200;scene.render.resolution_y=1000\ncapture('blue-wall-close',(-10.4,-3.5,2.05),(-6.52,-2.1,1.75),60,auto=False)\nreport={'model':",
 "'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()":"'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'base_renderer_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()",
}
for a,b in changes.items():
    if text.count(a)!=1:raise RuntimeError('Renderer anchor changed: '+a)
    text=text.replace(a,b)
# Only inspected project-local source with literal bounded path/view changes.
exec(compile(text,str(SOURCE),'exec'),globals())
