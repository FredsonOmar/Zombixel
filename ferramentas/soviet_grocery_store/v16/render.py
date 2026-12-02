"""Same v15 camera/sky/light/material probes, only current model changes."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v15/render.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("output/soviet-grocery-store/v15-storefront","output/soviet-grocery-store/v16-grilles"),("candidate-a/soviet_grocery_store_v15.glb","candidate-c/soviet_grocery_store_v16.glb"),("BASE/'renders-after'","BASE/'renders-after-c'")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
anchor="capture('frame-close',(-.02,-6.8,2.45),(.47,-3.43,2.43),57,auto=False)";assert text.count(anchor)==1;text=text.replace(anchor,anchor+"\\ncapture('grille-close',(.5,-7,2.7),(.5,-3.53,2.42),55,auto=False)")
# Fixed locally owned render adapter, no untrusted input code.
exec(compile(text,str(SOURCE),'exec'),globals())
