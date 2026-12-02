"""V8 reimported entrance capture with fixed V7 camera/light comparison."""
from pathlib import Path
import os,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'v3/render.py'
text=SOURCE.read_text(encoding='utf-8')
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v8-entrance'",
 "MODEL=Path(os.environ.get('GROCERY_RENDER_MODEL',str(BASE/'model-r3/soviet_grocery_store_v3.glb'))).resolve()":"MODEL=Path(os.environ.get('GROCERY_V8_MODEL',str(BASE/'candidate-c/soviet_grocery_store_v8.glb'))).resolve()",
 "DEST=Path(os.environ.get('GROCERY_RENDER_OUT',str(BASE/'renders-final'))).resolve()":"DEST=Path(os.environ.get('GROCERY_V8_RENDER',str(BASE/'renders-final-c'))).resolve()",
 "    capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)":"    if os.environ.get('GROCERY_V8_VIEWS','close') in ('all','overview'):capture('reference-low-view',(-12.5,-15,1.0),(0,-.8,2.15),55)",
 "report={'model':":"if os.environ.get('GROCERY_V8_VIEWS','close') in ('all','close'):\n    scene.render.resolution_x=1400;scene.render.resolution_y=1200\n    capture('entrance-construction-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)\nreport={'model':",
 "'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()":"'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'base_renderer_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()",
}
for old,new in changes.items():
    if text.count(old)!=1:raise RuntimeError('Renderer anchor drift: '+old)
    text=text.replace(old,new)
exec(compile(text,str(SOURCE),'exec'),globals())
