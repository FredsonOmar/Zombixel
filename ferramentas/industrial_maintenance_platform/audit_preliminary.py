"""Run inherited generic checks on the preliminary candidate; not full QA."""
import importlib.util, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('batch_audit',ROOT/'ferramentas/workshop_service_batch/audit.py')
batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)
path=(ROOT/'output/industrial-maintenance-platform/rebuilds/preliminary/plataforma.glb').resolve()
report=batch.audit(path)
out=ROOT/'output/industrial-maintenance-platform/audit/preliminary-generic-red.json';out.parent.mkdir(parents=True,exist_ok=True)
if out.exists(): raise FileExistsError(out)
out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(json.dumps({'passed':report['passed'],'sha256':report['sha256'],'counts':report['counts'],'errors':report['errors']},ensure_ascii=False))
raise SystemExit(0 if report['passed'] else 1)
