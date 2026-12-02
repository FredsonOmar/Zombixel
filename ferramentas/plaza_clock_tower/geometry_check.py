"""Finite bounds contact checks on the actual audited, transformed GLB."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'output/plaza-clock-tower';p=O/'corrected.glb';a=json.loads((O/'corrected-audit.json').read_text());h=hashlib.sha256(p.read_bytes()).hexdigest();assert a['sha256']==h and a['status']=='PASS'
d={x['name']:x for x in a['geometry_evidence']['instances']}; tests=[]
def check(name,ok,detail):
 tests.append({'name':name,'pass':bool(ok),'detail':detail})
 if not ok: raise AssertionError((name,detail))
# glTF up Y; for each outward normal compare the inner extent of each small box to the face's outer extent.
for i,(axis,sgn) in enumerate([(2,1),(0,1),(2,-1),(0,-1)]):
 face=d[f'Face {i}'];fp=face['max' if sgn==1 else 'min'][axis]
 for name in [f'Marcacao {i} {j:02d}' for j in range(12)]+[f'Hora {i}',f'Minuto {i}']:
  q=d[name];inner=q['min' if sgn==1 else 'max'][axis]; outer=q['max' if sgn==1 else 'min'][axis];gap=abs(inner-fp)
  check(name,gap<2e-5 and abs((outer-inner)*sgn-.038)<2e-5,{'face_plane':fp,'inner':inner,'outer':outer,'gap':gap})
# The solid pyramid underside and top of crown must meet in transformed Y coordinates.
r=d['Cobertura quatro aguas'];c=d['Coroa superior'];gap=abs(r['min'][1]-c['max'][1]);check('roof_crown_bounds',gap<2e-5,{'roof_min_y':r['min'][1],'crown_max_y':c['max'][1],'gap':gap,'limitation':'bounds only, not triangle-ray structural proof'})
(O/'geometry-check.json').write_text(json.dumps({'glb_sha256':h,'status':'PASS','checks':tests,'scope':'56 dial plane/depth checks; roof bounds only; finite bounds not full collision'},indent=2),encoding='utf8');print('PASS',len(tests),h)
