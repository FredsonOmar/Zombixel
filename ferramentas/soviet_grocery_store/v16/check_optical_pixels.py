"""Same five optical image controls on the final grille model."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'v11/check_optical_pixels.py';text=SOURCE.read_text(encoding='utf-8');a="BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'";assert text.count(a)==1;text=text.replace(a,"BASE=ROOT/'output/soviet-grocery-store/v16-grilles'")
# Only fixed locally owned observer source is executable.
exec(compile(text,str(SOURCE),'exec'),globals())
