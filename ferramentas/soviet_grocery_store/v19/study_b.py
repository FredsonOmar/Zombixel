"""Resume only unfinished external-light pair from preserved partial study A."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE/'study.py';text=SOURCE.read_text(encoding='utf-8')
for a,b in [("BASE/'study-a'","BASE/'study-b'"),("scene.render.resolution_x=900;scene.render.resolution_y=650;scene.cycles.samples=128","scene.render.resolution_x=650;scene.render.resolution_y=470;scene.cycles.samples=64"),("capture('original-128',position,target,40,auto=False)","# Existing A baseline retained, do not redo completed higher-sample views."),("capture('shadow-caustics-128',position,target,40,auto=False)","# Existing A shadow-caustics view retained."),("'samples_per_view':128","'samples_per_view':64")]:
 if text.count(a)!=1:raise ValueError(a)
 text=text.replace(a,b)
# Only checked owned study source executes.
exec(compile(text,str(SOURCE),'exec'),globals())
