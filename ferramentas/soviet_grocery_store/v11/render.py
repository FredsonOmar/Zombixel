"""Reimport current all-glass model: side first, then complete scoped captures."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'v9/render.py'
text=SOURCE.read_text(encoding='utf-8')
anchor="capture('entrance-glass-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)"
shots="""mode=os.environ.get('GROCERY_V11_TARGET','side')
if mode in ('all','entry'):capture('entrance-glass-close',(-4.5,-12,2.5),(-2.73,-3.4,2.1),70,auto=False)
scene.render.resolution_x=1400;scene.render.resolution_y=900
if mode in ('all','front'):capture('front-display-glass',(2.7,-13,2.9),(2.7,-3.415,2.4),45,auto=False)
scene.render.resolution_x=1000;scene.render.resolution_y=1000
if mode in ('all','side'):capture('side-window-glass',(-11,0,2.7),(-6.55,1.11,2.27),60,auto=False)"""
changes={
 "BASE=ROOT/'output/soviet-grocery-store/v9-glass'":"BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'",
 "BASE/'candidate/soviet_grocery_store_v9.glb'":"BASE/'candidate/soviet_grocery_store_v11.glb'",
 "if len(glass_probe)!=6:":"if len(glass_probe)!=7:",
 anchor:shots.replace('\n','\\n'),
}
for a,b in changes.items():
 if text.count(a)!=1:raise RuntimeError('Capture anchor drift: '+a)
 text=text.replace(a,b)
exec(compile(text,str(SOURCE),'exec'),globals())
