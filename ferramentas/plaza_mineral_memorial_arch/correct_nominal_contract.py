"""Correct only malformed independent nominal side-face indices; keep source RED."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/plaza-mineral-memorial-arch'
p=OUT/'specification.json';q=OUT/'specification-parent.json'
assert not q.exists();source=json.loads(p.read_text(encoding='utf8'))
fix=[]
for name,part in source['parts'].items():
    if not name.startswith('voussoir_'):continue
    old=part['faces'];assert len(part['vertices'])==8 and old[2:]==[[0,0,5,1],[1,1,6,2],[2,2,7,3],[3,3,4,0]]
    part['faces']=old[:2]+[[i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)]
    fix.append(name)
source['parent_correction']={'scope':'Independent specification side-index typo only, no model/builder changes','original_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'parts':fix,'historical_failed_report':'parent-geometry.json'}
with q.open('x',encoding='utf8') as f:json.dump(source,f,indent=2,allow_nan=False)
print('NOMINAL_SIDE_INDEX_CORRECTION',len(fix))
