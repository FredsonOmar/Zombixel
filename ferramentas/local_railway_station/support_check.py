"""Check selected exported box support and butt joints from audited world bounds."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2];o=R/'output/local-railway-station';m=R/'assets/environment_3d/local_railway_station/estacao_ferroviaria.glb'
def main():
 a=json.loads((o/'audit.json').read_text(encoding='utf8'));assert a['status']=='PASS' and a['sha256']==hashlib.sha256(m.read_bytes()).hexdigest()
 ns=a['geometry_evidence']['instances'];one=lambda s:next(n for n in ns if n['name']==s)
 platform=one('Plataforma baixa');canopy=one('Marquise');pillars=[n for n in ns if n['name'].startswith('Pilar marquise')];assert len(pillars)==4
 for p in pillars:
  assert abs(p['min'][1]-platform['max'][1])<1e-5 and abs(p['max'][1]-canopy['min'][1])<1e-5
  for axis in (0,2):assert p['min'][axis]>=platform['min'][axis] and p['max'][axis]<=platform['max'][axis] and p['min'][axis]>=canopy['min'][axis] and p['max'][axis]<=canopy['max'][axis]
 front=one('Parede frontal superior');rear=one('Parede posterior');sides=[n for n in ns if n['name'].startswith('Parede lateral')];assert len(sides)==2
 for s in sides:
  assert abs(s['min'][2]-rear['max'][2])<1e-5 and abs(s['max'][2]-front['min'][2])<1e-5
 gables=[n for n in ns if n['name'].startswith('Empena fechada')];assert len(gables)==2
 for g in gables:assert abs(g['min'][1]-front['max'][1])<1e-5
 r={'status':'PASS','sha256':a['sha256'],'tolerance_m':1e-5,'checks':'4 box columns at platform/canopy faces and footprint; 2 wall side butt joints; 2 gable base-to-wall elevations','limitations':'Bounds checks do not establish roof triangle contact, actual apertures, exhaustive shell closure, overlaps, collision or structural safety.'}
 (o/'support-check.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(json.dumps(r))
if __name__=='__main__':main()
