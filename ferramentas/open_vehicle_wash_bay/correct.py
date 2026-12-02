"""Guarded measured tangent repair of frozen staging builds only."""
from pathlib import Path
import importlib.util,json,shutil,hashlib
R=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('tangent_correction',R/'ferramentas/roadside_return_point/tangent_correction.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for run in ('run1','run2'):
 p=R/'output/open-vehicle-wash-bay'/run;src=p/'baia_lavagem.glb';dst=p/'baia_lavagem_corrected.glb';shutil.copyfile(src,dst)
 report=m.correct(dst,p/'correction.json'); audit=m.module.RoadAudit(dst).run();(p/'corrected-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
 print(run,report['status'],audit['status'],len(audit['errors']),len(audit['warnings']),hashlib.sha256(dst.read_bytes()).hexdigest())
