"""Pre-render audit of staged GLB; uses shared readers without modifying them."""
import importlib.util, json, hashlib, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
v=load('corridor_validator',ROOT/'ferramentas/hospital_corridors/validate.py')
t=load('tangent_check',ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
def main():
 path=ROOT/'output/rural-barn/candidate.glb'; a=v.Audit(path); result=a.run()
 class Adapter:
  doc=a.doc
  def accessor(self,i): return None,a.accessor(i)
 tangent=t.audit_tangent_basis(Adapter())
 from structure import audit as structural_audit
 structural=structural_audit(a)
 report={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'container':result,'tangents':tangent,'support_and_closure':structural}
 (path.parent/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print(json.dumps(report,indent=2,ensure_ascii=False))
 # Fail closed: a passing accessor audit does not establish structural support.
 return int(bool(result['errors'] or result['metrics']['degenerate_triangles'] or not tangent['passed'] or not structural['passed']))
if __name__=='__main__': sys.exit(main())
