"""Read-only independent shared GLB audit for the bandstand."""
import importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/public_square_bandstand/coreto_praca.glb'
spec=importlib.util.spec_from_file_location('shared_garage_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
def audit(path=MODEL): return shared.audit(path)
if __name__=='__main__':
 report=audit(Path(sys.argv[1]) if len(sys.argv)>1 else MODEL);print(json.dumps(report,indent=2,ensure_ascii=False));sys.exit(0 if report['passed'] else 1)
