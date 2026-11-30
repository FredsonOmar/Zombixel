"""Same five positive/negative optical controls on the white-interior GLB."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'v11/check_optical_pixels.py'
text=SOURCE.read_text(encoding='utf-8')
for a,b in {
 "BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'":"BASE=ROOT/'output/soviet-grocery-store/v12-white-interior'",
 "BASE/'review'":"BASE/'review-a'",
}.items():
 if text.count(a)!=(2 if a=="BASE/'review'" else 1):raise ValueError('Optical observer anchor drift: '+a)
 text=text.replace(a,b)
# Only fixed project observer code with literal path replacements, no remote data.
exec(compile(text,str(SOURCE),'exec'),globals())
