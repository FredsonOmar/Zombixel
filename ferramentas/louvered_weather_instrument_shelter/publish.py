"""Exclusive first publication after current louvered-shelter evidence reconciliation."""
from pathlib import Path
import argparse,copy,importlib.util,json,os,subprocess,sys
import final_verify as verifier
from geometry_complete import ROOT,OUT,guard,sha,safe_file
BUILD=[ROOT/'ferramentas/louvered_weather_instrument_shelter'/n for n in verifier.LOCAL]+[ROOT/p for p in verifier.HELPERS]+[ROOT/p for p in verifier.AUDITORS]+[verifier.EXE]
GEO=[ROOT/'ferramentas/louvered_weather_instrument_shelter'/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in verifier.HELPERS]
AUDIT=[ROOT/'ferramentas/louvered_weather_instrument_shelter'/n for n in ('run_auditors.py','build.py','ownhelpers.py','exported_checks.py','geometry_complete.py','ownership.json')]+[ROOT/p for p in ('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def preflight(d,g,a):
 assert d['passed'] and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2]
 for snapshot in d['snapshots']:verifier.dependencies(snapshot,BUILD)
 verifier.dependencies(g['recipe_hashes'],GEO)
 assert a['dependency_hashes_before']==a['dependency_hashes_after']
 verifier.dependencies(a['dependency_hashes_after'],AUDIT)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check-only',action='store_true');args=ap.parse_args()
 claim=read(guard());d=read(safe_file('determinism.json'));g=read(safe_file('geometry-report.json'));a=read(safe_file('auditor-receipt.json'));preflight(d,g,a)
 controls={}
 for label in ('empty_recipe','missing_convex_helper'):
  bad=copy.deepcopy(g)
  if label=='empty_recipe':bad['recipe_hashes']={}
  else:bad['recipe_hashes']={k:v for k,v in bad['recipe_hashes'].items() if verifier.identity(k)!=verifier.identity(ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')}
  try:preflight(d,bad,a)
  except ValueError:controls[label]=True
  else:raise AssertionError('Incomplete recipe accepted: '+label)
 cmd=[sys.executable,'-B',str(ROOT/'ferramentas/louvered_weather_instrument_shelter/final_verify.py')];p=subprocess.run(cmd,capture_output=True,timeout=240)
 safe_file('publication-verification.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode(errors='replace')
 c=read(safe_file('completion-report.json'));h=c['sha256'];assert c['passed'] and read(guard())==claim
 for name,digest in c['artifact_hashes'].items():assert sha(safe_file(name))==digest
 assert sha(safe_file('shelter_a.glb'))==h==sha(safe_file('shelter_b.glb'))
 spec=importlib.util.spec_from_file_location('shelter_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);inv=v.glb_inventory(safe_file('shelter_a.glb'))
 assert inv['meshes']==48 and inv['triangles']==576 and not inv['images']
 if args.check_only:print(json.dumps(dict(passed=True,sha256=h,check_only=True,recipe_controls=controls)));return
 model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
 assert model.parent.parent.resolve()==(ROOT/'assets/environment_3d').resolve() and not model.parent.is_symlink()
 record=dict(id=claim['id'],label=claim['label'],sha256=h,meshes=inv['meshes'],triangles=inv['triangles'],bounds_gltf=inv['bounds'],dimensions_gltf=inv['dimensions'],scope=claim['scope'],human_appearance_approved=False,engine_integration=False,provenance=dict(method='Original local Mixar/bpy script-authored geometry',materials='Three analytic matte PBR materials; no image maps or tangent basis corners checked'),evidence=dict(completion_sha256=sha(safe_file('completion-report.json')),geometry_sha256=sha(safe_file('geometry-report.json')),publisher_sha256=sha(Path(__file__))),limitations=['Uniform analytic pale paint/mineral/roof materials, sharp edges and repeated louver blades; no texture maps or detailed fixings.','Static empty louvered shelter, no instruments or operable door; no unique door hardware. No meteorological calibration, thermal, ventilation, weatherproofing, load, engineering or safety certification.','Finite triangle/contact/ray checks do not certify physics, Godot, collision, LOD, gameplay or aesthetic approval.','Repeatability in same environment; bundled exporter/runtime not independently inventoried.'])
 model.parent.mkdir(exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
 with pending.open('xb') as f:f.write(safe_file('shelter_a.glb').read_bytes());f.flush();os.fsync(f.fileno())
 assert sha(pending)==h and read(guard())==claim
 with sidecar.open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
 assert not model.exists() and not meta.exists();pending.rename(model)
 try:sidecar.rename(meta)
 except Exception:
  if sha(model)==h:model.rename(pending)
  raise
 assert sha(model)==h and read(meta)==record
 result=dict(passed=True,model=claim['model'],sha256=h,**inv,recipe_controls=controls,publication='Exclusive first write with exception rollback; not crash-atomic pair')
 safe_file('parent-publication.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()