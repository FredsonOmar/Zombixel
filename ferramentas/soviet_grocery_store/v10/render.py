"""Fixed-camera whole entrance plus actual handle/stile detail from GLB."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'v9/render.py'
text=SOURCE.read_text(encoding='utf-8')
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v9-glass'":"BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'",
 "BASE/'candidate/soviet_grocery_store_v9.glb'":"BASE/'candidate/soviet_grocery_store_v10.glb'",
 "capture('entrance-glass-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)":"capture('entrance-glass-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)\\nscene.render.resolution_x=1000;scene.render.resolution_y=1000\\ncapture('pull-on-metal-close',(-3.8,-5.7,1.82),(-3.335,-3.42,1.82),65,auto=False)",
}
for a,b in changes.items():
 if text.count(a)!=1:raise RuntimeError('Capture anchor drift: '+a)
 text=text.replace(a,b)
exec(compile(text,str(SOURCE),'exec'),globals())
