"""Rebuild final GLB: guarded source -> raw audit -> measured fix -> strict audit."""
from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2]
MIXAR='C:/Program Files/Mixar/mixar.exe'
def main():
 owner=json.loads((R/'ferramentas/telecom_lattice_mast/ownership.json').read_text(encoding='utf8'))
 if owner.get('owner')!='water-tower-footbridge-continuous-structures' or owner.get('asset_id')!='telecom_lattice_mast':raise RuntimeError('ownership mismatch')
 out=R/'output/telecom-lattice-mast';out.mkdir(parents=True,exist_ok=True)
 model=R/'assets/environment_3d/telecom_lattice_mast/mastro_telecom.glb';raw=out/'audit-raw.json';final=out/'audit.json'
 subprocess.run([MIXAR,'-b','--threads','4','--factory-startup','--python-exit-code','5','--python',str(R/'ferramentas/telecom_lattice_mast/build.py')],check=True)
 def audit(path):
  subprocess.run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(model),'--report',str(path)],check=True)
  return json.loads(path.read_text())
 d=audit(raw)
 if d['errors']:raise RuntimeError('raw audit errors')
 bases=[x.get('tangent_basis',{}) for x in d['primitives']]
 if all(x.get('vertex_triangle_samples',0)>0 and x['handedness_mismatch_samples']==x['vertex_triangle_samples'] and not x['opposite_tangent_direction_samples'] and not x['uv_degenerate_triangles'] and not x['geometric_degenerate_triangles_skipped'] for x in bases):
  # Correction reads a report whose hash is required to match the raw GLB.
  final.write_bytes(raw.read_bytes());subprocess.run([sys.executable,str(R/'ferramentas/telecom_lattice_mast/fix_tangents.py')],check=True)
 elif d['warnings']:raise RuntimeError('raw audit warning not uniform inversion; inspect before correction')
 d=audit(final)
 if d['status']!='PASS' or d['warnings'] or d['errors']:raise RuntimeError('final audit not clean')
 print('FINAL_SHA256',hashlib.sha256(model.read_bytes()).hexdigest())
if __name__=='__main__':main()
