"""Reuse the five physical-glass image controls on actual v13 browser frames."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v11/check_optical_pixels.py';text=SOURCE.read_text(encoding='utf-8')
for a,b,count in [("BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'","BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish'",1),("BASE/'review'","BASE/'review-b'",2),("dest=BASE/'optical-pixel-checks.json'","dest=BASE/'optical-pixel-checks-b.json'",1)]:
 if text.count(a)!=count:raise ValueError('Optical observer anchor drift')
 text=text.replace(a,b)
# Only fixed local observer source and checked literal paths are executable.
exec(compile(text,str(SOURCE),'exec'),globals())
