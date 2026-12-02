"""Matched material/geometry diagnostic: same camera/lights, shadows disabled."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
script=ROOT/'ferramentas/rural_watermill/render.py'
code=script.read_text(encoding='utf-8')
assert code.count('OUT = SOURCE.parent')==1 and code.count("data.shape = 'DISK'")==1
out=ROOT/'output/rural-watermill/shadow-probe';out.mkdir(exist_ok=True)
code=code.replace('OUT = SOURCE.parent',f'OUT = Path({str(out)!r})')
code=code.replace("data.shape = 'DISK'","data.shape = 'DISK'\n    data.use_shadow = False")
for line in ["render('whole', (-2, -2, 1.25))","render('opposite', (2, 2, 1.25))","render('top', (0, 0, 1))"]:
 assert code.count(line)==1;code=code.replace(line,'')
exec(compile(code,str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
(out/'probe-purpose.json').write_text(json.dumps({'scope':'Same current GLB, camera and lights; light shadows disabled to isolate dark stripe cause. Diagnostic only, not final material acceptance.','source_script_sha256':hashlib.sha256(script.read_bytes()).hexdigest()},indent=2),encoding='utf-8')
