"""Same-light reimported views of removed reference-excluded accessories."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in {"BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'":"BASE=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp'","BASE/'model-r3/soviet_grocery_store_v3.glb'":"BASE/'candidate/soviet_grocery_store_v14.glb'","BASE/'renders-final'":"BASE/'renders-after'"}.items():
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':")
text=text[:start]+"scene.render.resolution_x=1100;scene.render.resolution_y=760\ncapture('side-accessories',(-11,-6,4.2),(-6.5,-1.4,3.25),47,auto=False)\ncapture('exterior-context',(-12.5,-15,1.0),(0,-.8,2.15),55)\n"+text[end:]
exec(compile(text,str(SOURCE),'exec'),globals())
