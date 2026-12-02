"""Fixed-light corner comparison and whole building from actual current reimport."""
from pathlib import Path
import ast
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SOURCE=HERE.parent/'v3/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE=ROOT/'output/soviet-grocery-store/v3-reference-study'","BASE=ROOT/'output/soviet-grocery-store/v18-corner'"),("BASE/'model-r3/soviet_grocery_store_v3.glb'","BASE/'candidate-e/soviet_grocery_store_v18.glb'"),("BASE/'renders-final'","BASE/'renders-after-e'")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
previous=ast.parse((HERE.parent/'v15/render.py').read_text(encoding='utf-8'));shots=next(n.value.value for n in previous.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='shots' for t in n.targets));sky=shots[:shots.index('materials=[]')]
shots=sky+"""scene.render.resolution_x=900;scene.render.resolution_y=1000
capture('corner-close',(-10,-7,2.6),(-6.4,-3.45,2.3),61,auto=False)
scene.render.resolution_x=1100;scene.render.resolution_y=760
capture('exterior-context',(-12.5,-15,1.0),(0,-.8,2.15),55)
capture('corner-low',(-9,-6,1.25),(-6.35,-3.43,.9),57,auto=False)
capture('corner-upper',(-9,-6,4.05),(-6.38,-3.43,3.83),48,auto=False)
capture('left-wall',(-11,-2.9,2.8),(-6.48,-2.4,2.3),46,auto=False)
"""
start=text.index("if os.environ.get('GROCERY_FIXED_ONLY')");end=text.index("report={'model':");text=text[:start]+shots+text[end:]
# Fixed project-owned render helper only; no untrusted executable source.
exec(compile(text,str(SOURCE),'exec'),globals())
