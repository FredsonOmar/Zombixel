"""Read-only staging audits; never publishes."""
import importlib.util,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('road_audit',R/'ferramentas/roadside_return_point/audit.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for run in ('run1','run2'):
 p=R/'output/open-vehicle-wash-bay'/run/'baia_lavagem.glb'
 result=m.RoadAudit(p).run()
 (p.parent/'audit.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
 print(run,result['status'],'errors',len(result['errors']),'warnings',len(result['warnings']),'primitives',len(result['primitives']))
 print('warnings:',result['warnings'][:3])
