"""Same independent optical pixel control against current corner derivative."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v11/check_optical_pixels.py';text=SOURCE.read_text(encoding='utf-8');a="BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'";assert text.count(a)==1;text=text.replace(a,"BASE=ROOT/'output/soviet-grocery-store/v18-corner'")
# Fixed project-owned observer only; no untrusted executable input.
exec(compile(text,str(SOURCE),'exec'),globals())
