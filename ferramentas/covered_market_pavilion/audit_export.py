"""Independent shared resource and derivative tangent audit."""
import importlib.util, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/covered_market_pavilion/pavilhao_feira.glb'
spec=importlib.util.spec_from_file_location('market_shared_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
def audit(path=MODEL): return shared.audit(path)
if __name__=='__main__':
 r=audit(Path(sys.argv[1]) if len(sys.argv)>1 else MODEL);print(json.dumps(r,indent=2));sys.exit(not r['passed'])
