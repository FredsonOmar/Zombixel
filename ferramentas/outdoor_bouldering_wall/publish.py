"""Publish only the independently reconciled wall candidate, not shared assets."""
from pathlib import Path
import argparse,copy,importlib.util,json,os,subprocess,sys
from geometry_complete import ROOT,OUT,guard,sha,safe_file
BUILD={'ferramentas/outdoor_bouldering_wall/'+n for n in ('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','ownership.json')}
GEOMETRY={'ferramentas/outdoor_bouldering_wall/'+n for n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json')}|{'ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py'}
AUDIT={'ferramentas/outdoor_bouldering_wall/'+n for n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json','run_auditors.py')}|{'ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py'}
EXE=Path('C:/Program Files/Mixar/mixar.exe')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def dependencies(receipt,required):
    actual={str(Path(k).resolve()):v for k,v in receipt.items()}
    assert set(actual)=={str(p.resolve()) for p in required},'Required dependency set mismatch'
    for p,d in actual.items():assert sha(Path(p))==d,p

def preflight(d,g,a):
    assert d['passed'] and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2]
    # The receipt intentionally includes both absolute and relative paths; normalize keys.
    for snapshot in d['snapshots']:dependencies(snapshot,{ROOT/p for p in BUILD|GEOMETRY}|{EXE})
    dependencies(g['recipe_hashes'],{ROOT/p for p in GEOMETRY})
    assert a['dependency_hashes_before']==a['dependency_hashes_after']
    dependencies(a['dependency_hashes_after'],{ROOT/p for p in AUDIT})

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check-only',action='store_true');args=ap.parse_args()
    claim=read(guard());d=read(safe_file('determinism.json'));g=read(safe_file('geometry-report.json'));a=read(safe_file('auditor-receipt.json'))
    preflight(d,g,a)
    controls={}
    for label in ('empty_recipe','missing_convex_helper'):
        broken=copy.deepcopy(g)
        if label=='empty_recipe':broken['recipe_hashes']={}
        else:
            helper=next(k for k in broken['recipe_hashes'] if Path(k)==Path('ferramentas/ground_solar_panel_array/qa_convex_coverage.py'))
            del broken['recipe_hashes'][helper]
        try:preflight(d,broken,a)
        except AssertionError:controls[label]=True
        else:raise AssertionError('Invalid recipe accepted: '+label)
    p=subprocess.run([sys.executable,'-B',str(ROOT/'ferramentas/outdoor_bouldering_wall/final_verify.py')],capture_output=True,timeout=180)
    safe_file('publication-verification.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode(errors='replace')
    c=read(safe_file('completion-report.json'));h=c['sha256'];assert c['passed'] and read(guard())==claim
    for name,digest in c['artifact_hashes'].items():assert sha(safe_file(name))==digest
    assert sha(safe_file('climb_a.glb'))==h==sha(safe_file('climb_b.glb'))
    spec=importlib.util.spec_from_file_location('wall_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    inv=v.glb_inventory(safe_file('climb_a.glb'));assert inv['meshes']==26 and inv['triangles']==312 and not inv['images']
    if args.check_only:print(json.dumps(dict(passed=True,sha256=h,check_only=True,recipe_controls=controls)));return
    model=ROOT/claim['model'];meta=model.with_suffix('.asset.json');assert not model.exists() and not meta.exists()
    assert model.parent.parent.resolve()==(ROOT/'assets/environment_3d').resolve() and not model.parent.is_symlink()
    record=dict(id=claim['id'],label=claim['label'],sha256=h,meshes=inv['meshes'],triangles=inv['triangles'],bounds_gltf=inv['bounds'],dimensions_gltf=inv['dimensions'],scope=claim['scope'],human_appearance_approved=False,engine_integration=False,provenance=dict(method='Original local Mixar/bpy script-authored geometry',materials='Five analytic PBR materials; no image maps or tangent basis checked'),evidence=dict(completion_sha256=sha(safe_file('completion-report.json')),geometry_sha256=sha(safe_file('geometry-report.json')),publisher_sha256=sha(Path(__file__))),limitations=['Simplified planar panels, sharp metal members and repeated faceted holds, no bolts/wear/texture maps.','Artistic environmental structure; not equipment, route, load or safety certification.','Static only: no climbing interaction, collisions, LOD, animation or engine validation.','Finite triangle/contact/ray tests are not exhaustive physical acceptance.','Repeatability in the same environment; bundled exporter/runtime not independently inventoried.'])
    model.parent.mkdir(exist_ok=True);pending=model.with_suffix('.glb.pending');sidecar=meta.with_suffix('.json.pending')
    with pending.open('xb') as f:f.write(safe_file('climb_a.glb').read_bytes());f.flush();os.fsync(f.fileno())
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
