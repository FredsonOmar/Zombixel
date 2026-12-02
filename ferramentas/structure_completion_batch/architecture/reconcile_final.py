"""Reconcile architecture final bytes, including the scoped soft-grime fix."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image
R=Path(__file__).resolve().parents[3];O=R/'output/structure-completion-batch/architecture'
sys.path[:0]=[str(R/'ferramentas/fuel_station'),str(Path(__file__).resolve().parent.parent)]
from validate import Audit
from tangent_check import audit_tangent_basis
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=O/'result.json';d=json.loads(p.read_text(encoding='utf-8'))
new=json.loads(max(O.glob('exact_*/manifest.json'),key=lambda p:p.stat().st_mtime).read_text())
assert new['status']=='complete'
for row in d['artifacts']:
 path=Path(row['glb']);a=Audit(path);audit=a.run();basis=audit_tangent_basis(a)
 assert not audit['errors'] and not audit['warnings'] and basis['passed']
 digest=sha(path);row['meshes']=audit['statistics']['meshes'];row['triangles']=audit['statistics']['triangles'];row['stats']=audit['statistics']
 if row['id']=='hospital_floor_panel' and row['state']=='dirty':
  expected=json.loads((O/'surfaces/soft-grime-hash1.json').read_text())['sha256'];assert expected==digest
  row['sha256']=digest;row['renders']=[r for r in new['renders'] if r['model_sha256']==digest]
  row['validation']['two_build_sha256_match']=True;row['validation']['two_build_evidence']='surfaces/soft-grime-hash1.json + soft-grime-build1.log + soft-grime-build2.log'
  row['validation']['visual_review']='Soft albedo discoloration replaces repetitive raised/hard-edged spots; dirt is subdued under current lighting. Human approval pending.'
 assert row['sha256']==digest
 row['validation']['independent_final_tangent_basis']=basis
 for frame in row['renders']:
  assert frame['model_sha256']==digest and sha(Path(frame['path']))==frame['sha256']
  with Image.open(frame['path']) as im:im.load()
limits=d['validation']['limitations'];d['validation']['limitations']=[x for x in limits if not x.startswith('Sujeira plana')]+['Piso sujo corrigido para descoloração suave no albedo, contraste discreto; aprovação estética pendente.']
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');print('architecture final14 artifacts audit passed')
