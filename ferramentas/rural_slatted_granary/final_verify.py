"""Executed reconciliation of exact staged model, current recipes and inspected PNGs.
Offline technical evidence only. No publication or Godot/regression execution.
"""
import json, re, struct, subprocess, sys
from pathlib import Path
from collections import Counter
from PIL import Image, ImageStat
from geometry_complete import guard,safe_file,sha,ROOT,OUT,recipe_hashes
VIEWS={'whole','opposite','top','detail'}
LOCAL=('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','run_auditors.py','final_verify.py','ownership.json')
HELPERS=('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')
EXE=Path('C:/Program Files/Mixar/mixar.exe')
def identity(path):
 p=Path(str(path).replace('\\','/'))
 return str((p if p.is_absolute() else ROOT/p).resolve()).replace('\\','/').casefold()
def dependencies(mapping,required):
 if not isinstance(mapping,dict) or not mapping:raise ValueError('Empty recipe')
 normalized={}
 for path,digest in mapping.items():
  k=identity(path)
  if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('Malformed digest')
  if k in normalized and normalized[k]!=digest:raise ValueError('Conflicting dependency aliases')
  normalized[k]=digest
 missing={identity(p) for p in required}-set(normalized)
 if missing:raise ValueError('Missing required recipe: '+repr(sorted(missing)))
 for path,digest in mapping.items():
  p=Path(str(path).replace('\\','/'));p=p if p.is_absolute() else ROOT/p
  if not p.is_file() or sha(p)!=digest:raise ValueError('Stale recipe '+str(p))
 return normalized

def geometry(g):
 expected=Counter(pier_base=4,beam_pier=4,post_floor=4,eave_post=4,floor_beam=2,wedge_eave=2,roof_eave_incline=2,roof_ridge_incline=2,wall_slat_floor=27,wall_slat_eave=27,side_rail_eave=4,ridge_post_rail=2,ridge_beam_post=2,side_slat_floor=22,side_slat_rail=22,door_jamb_floor=2,door_jamb_eave=2,door_header_jamb=2,door_rail_jamb=4,door_lower_rail_floor=1,door_header_eave=1,door_slat_floor=7,door_slat_header=7,door_slat_rail=14,roof_ridge_seam=1)
 assert g['passed'] and not g['errors'] and g['mesh_count']==87 and g['triangle_count']==1048
 assert g['convex_count']==87 and not g['invalid_shapes'] and g['distinct_component_pairs_reconciled']==3741
 assert g['inventory']==dict(passed=True,missing=[],extra=[])
 assert not g['positive_volume_intersections'] and not g['same_facing_exterior_coplanars']
 assert Counter(j['kind'] for j in g['interfaces'])==expected
 assert all(j['passed'] and abs(j['signed_gap_m'])<=2e-5 and abs(j['covered_area_m2']-j['target_area_m2'])<=j['area_budget_m2'] for j in g['interfaces'])
 ids=lambda rows:{(j['kind'],j['part'],j['support']) for j in rows}
 assert len(ids(g['interfaces']))==171 and ids(g['interfaces'])==ids(g['interface_negative_controls'])
 for n in g['interface_negative_controls']:
  assert n['passed'] and set(n['cases'])=={'removed_support','separated_2mm','buried_2mm','lateral_contact_loss','partial_fixed_area_loss','support_contact_triangle_removed'} and all(x['rejected'] for x in n['cases'].values())
  r=n['cases']['partial_fixed_area_loss']['measurement'];assert 0<r['covered_area_m2']<r['target_area_m2']-r['area_budget_m2']
 graph=g['contact_graph'];assert graph==dict(expected_pair_count=171,actual_pair_count=171,missing=[],unexpected=[],ground_reachable_components=87,disconnected=[])
 assert len(g['opposed_contacts'])==171
 assert g['ground_datum']['passed'] and len(g['ground_datum']['feet'])==4
 assert len(g['ground_negative_controls'])==10 and all(g['ground_negative_controls'].values())
 assert len(g['observer_controls'])==11 and all(x['passed'] for x in g['observer_controls'])
 assert Counter(r['kind'] for r in g['finite_ray_samples'])==Counter(wall_gap_B=32,wall_gap_F=16,side_gap_L=20,side_gap_R=20,door_gap=6,underfloor_open=6,positive_roof_B=3,positive_roof_F=3,positive_door=7)
 assert all(r['passed'] for r in g['finite_ray_samples'])
 assert g['recipe_hashes']==recipe_hashes()
 dependencies(g['recipe_hashes'],[ROOT/'ferramentas/rural_slatted_granary'/n for n in LOCAL if n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json')]+[ROOT/p for p in HELPERS])

def main():
 guard();model=safe_file('granary_a.glb');h=sha(model);assert sha(safe_file('granary_b.glb'))==h
 cmd=[sys.executable,'-B',str(ROOT/'ferramentas/rural_slatted_granary/exported_checks.py')]
 p=subprocess.run(cmd,capture_output=True,timeout=180);log=safe_file('geometry-verified.log');log.write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stderr)
 read=lambda name:json.loads(safe_file(name).read_text(encoding='utf8'))
 g=read('geometry-report.json');geometry(g)
 n=read('normal-report.json');assert n['pass'] and len(n['objects'])==87 and sum(o['triangles'] for o in n['objects'])==1048
 assert all(o['pass'] and not o['degenerate_triangles'] and not o['bad_corner_normals'] and all(c['pass'] and c['signed_volume']>0 and not c['non_two_sided_edges'] and not c['inconsistent_edges'] for c in o['components']) for o in n['objects'])
 r=read('resource-report.json');assert r['status']=='pass' and r['meshes']==87 and r['primitives']==87 and not r['images'] and r['tangent_audit']['passed']
 a=read('auditor-receipt.json');assert a['passed'] and a['dependency_hashes_before']==a['dependency_hashes_after'] and len(a['runs'])==2
 auditorrequired=[ROOT/p for p in ('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')]+[ROOT/'ferramentas/rural_slatted_granary'/n for n in ('run_auditors.py','build.py','exported_checks.py','geometry_complete.py','ownership.json')]
 dependencies(a['dependency_hashes_after'],auditorrequired)
 for run in a['runs']:assert run['returncode']==0 and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256']
 d=read('determinism.json');assert d['passed'] and len(d['runs'])==2 and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2]
 required=[ROOT/'ferramentas/rural_slatted_granary'/n for n in LOCAL]+[ROOT/p for p in HELPERS]+[EXE]
 dependencies(d['snapshots'][2],required)
 controls={}
 for name,mutant in [('empty',{}),('missing_convex_helper',{k:v for k,v in d['snapshots'][2].items() if identity(k)!=identity(ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')})]:
  try:dependencies(mutant,required);controls[name]=False
  except ValueError as e:controls[name]=True
  assert controls[name],name
 aliasmap={str(ROOT/'ferramentas/rural_slatted_granary/build.py'):sha(ROOT/'ferramentas/rural_slatted_granary/build.py'),'ferramentas\\rural_slatted_granary\\build.py':sha(ROOT/'ferramentas/rural_slatted_granary/build.py')}
 controls['absolute_relative_backslash_aliases']=len(dependencies(aliasmap,[ROOT/'ferramentas/rural_slatted_granary/build.py']))==1
 aliasmap['ferramentas/rural_slatted_granary/build.py']='0'*64
 try:dependencies(aliasmap,[ROOT/'ferramentas/rural_slatted_granary/build.py']);controls['conflicting_alias_rejected']=False
 except ValueError:controls['conflicting_alias_rejected']=True
 assert all(controls.values())
 assert len({x['pid'] for x in d['runs']})==2 and d['output_sha256']==[h,h]
 for run in d['runs']:assert run['returncode']==0 and run['output_sha256']==h and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256'] and run['output_bytes']==safe_file(run['output']).stat().st_size
 manifest=read('render-report.json');assert manifest['status']=='complete' and manifest['source_sha256']==h
 assert set(manifest['images'])==VIEWS and set(manifest['view_records'])==VIEWS
 assert manifest['resolution']==[1100,1100] and manifest['samples']==32 and manifest['imported_meshes']==87 and manifest['engine']=='BLENDER_EEVEE'
 assert manifest['script_sha256']==sha(ROOT/'ferramentas/rural_slatted_granary/render.py') and manifest['claim_sha256']==sha(guard())
 for name,digest in manifest['qa_report_hashes'].items():assert sha(safe_file(name))==digest
 notes=read('visual-inspection.json');assert notes['model_sha256']==h and set(notes['views'])==VIEWS
 inspected={}
 for name in sorted(VIEWS):
  v=manifest['view_records'][name];png=safe_file(v['file']);assert v['file']==name+'.png' and v['sha256']==manifest['images'][name]==sha(png) and v['source_sha256']==h
  note=notes['views'][name];assert note['sha256']==v['sha256'] and note['inspected'] is True and len(note['observation'])>40
  with Image.open(png) as im:
   im.load();assert im.size==(1100,1100) and im.format=='PNG'
   stat=ImageStat.Stat(im.convert('RGB'));assert max(stat.stddev)>10
   pixel=dict(mode=im.mode,resolution=list(im.size),rgb_stddev=stat.stddev)
  if name!='detail':
   bounds=v['projected_assembly_bounds'];assert min(bounds['min'])>=.04 and max(bounds['max'])<=.96
  inspected[name]=dict(file=png.name,sha256=v['sha256'],source_sha256=h,inspected=True,observation=note['observation'],decoded_pixels=pixel)
 for report in (g,n,r,a,d):assert report['sha256']==h
 execution=read('render-execution.json');assert execution['returncode']==0 and execution['source_sha256']==h and sha(safe_file(execution['log']))==execution['log_sha256']
 raw=model.read_bytes();length=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+length]);assert len(doc['materials'])==4 and not doc.get('images') and not doc.get('animations') and not doc.get('skins')
 base=read('protected-baseline.json');stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.is_file() and sha(stop)==base[str(stop)] and sha(guard())==base['claim_sha256']
 history=OUT/'history-before-completion';old=json.loads((history/'geometry-report.json').read_text(encoding='utf8'));assert old['passed'] is False and old['sha256']!=h
 historical=json.loads((history/'manifest.json').read_text(encoding='utf8'))
 for original,digest in historical.items():
  path=Path(original);archived=history/(('source-'+path.name) if 'ferramentas' in path.parts else path.name);assert sha(archived)==digest
 artifacts=['granary_a.glb','granary_b.glb','geometry-report.json','normal-report.json','resource-report.json','auditor-receipt.json','determinism.json','render-report.json','render-execution.json','visual-inspection.json']+[v+'.png' for v in sorted(VIEWS)]
 report=dict(passed=True,sha256=h,artifact_hashes={name:sha(safe_file(name)) for name in artifacts},inspection=inspected,script_sha256=sha(Path(__file__)),geometry_execution=dict(command=cmd,returncode=p.returncode,log=log.name,log_sha256=sha(log)),counts=dict(meshes=87,triangles=1048,materials=4,embedded_images=0,component_pairs=3741,interfaces=len(g['interfaces']),interface_mutation_cases=sum(len(x['cases']) for x in g['interface_negative_controls']),ground_mutation_cases=len(g['ground_negative_controls']),observer_controls=len(g['observer_controls']),dependency_controls=len(controls),finite_rays=len(g['finite_ray_samples'])),dependency_controls=controls,world_bounds_m=g['world_bounds_m'],scope='Technical offline QA and exact four inspected reimported renders complete. Publication/browser/Godot/gameplay/aesthetic approval pending.',claim_sha256=sha(guard()),stop_preserved=True,history_files_preserved=len(historical),recipe_changes=['Inclined eave wedges follow actual roof underside across full width; ridge beam supported at both gable ends.','Side slat top rails; wall/door slats inset to full floor support; door jamb/header/rail interfaces closed.'],limitations=g['limitations'],issues=['Bundled Mixar add-ons emit SyntaxWarnings and use_nodes deprecation notices; executed final commands exit zero.','3.2 x 2.24 x 3.31 m artistic envelope; no engineering, safety, historical, storage, weatherproofing or ventilation certification.'])
 safe_file('completion-report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=True,sha256=h,counts=report['counts'],inspected_views=sorted(inspected),stop_preserved=True),indent=2))
if __name__=='__main__':main()
