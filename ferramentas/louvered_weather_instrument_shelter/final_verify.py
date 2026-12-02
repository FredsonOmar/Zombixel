"""Executed, fail-closed consolidation of the staged shelter. Offline only."""
import argparse,json,re,struct,subprocess,sys
from pathlib import Path
from collections import Counter
from PIL import Image,ImageStat
from geometry_complete import guard,safe_file,sha,ROOT,OUT,recipe_hashes
VIEWS={'whole','opposite','top','detail'}
LOCAL=('build.py','exported_checks.py','geometry_complete.py','repeat_build.py','render.py','run_auditors.py','final_verify.py','ownhelpers.py','ownership.json')
HELPERS=('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')
AUDITORS=('ferramentas/forest_lookout_tower/validate.py','ferramentas/timber_mine_entrance/normal_audit.py','ferramentas/structure_completion_batch/tangent_check.py')
EXE=Path('C:/Program Files/Mixar/mixar.exe');SOURCE=ROOT/'ferramentas/louvered_weather_instrument_shelter';T=2e-5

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
 from geometry_complete import JOBS,RAY_SPECS,EXPECTED,BASES
 ids=lambda rows:{(j['kind'],j['part'],j['support']) for j in rows}
 assert g['passed'] is True and not g['errors'] and g['mesh_count']==48 and g['triangle_count']==576
 assert g['convex_count']==48 and not g['invalid_shapes'] and g['distinct_component_pairs_reconciled']==1128
 assert g['inventory']==dict(passed=True,missing=[],extra=[])
 assert len(g['nominal_geometry'])==48 and {r['component'] for r in g['nominal_geometry']}==EXPECTED and all(r['passed'] and r['max_vertex_deviation_m']<=T for r in g['nominal_geometry'])
 assert not g['positive_volume_intersections'] and not g['same_facing_exterior_coplanars']
 assert len(g['interfaces'])==88 and ids(g['interfaces'])==ids(JOBS)==ids(g['interface_negative_controls'])
 assert {(j['part'],j['support']) for j in g['interfaces'] if j['kind']=='louver_end'}=={(wall+'_louver_%02d'%i,'post_'+corner) for wall,corners in [('front_door',('LF','RF')),('back',('LB','RB')),('left',('LF','LB')),('right',('RF','RB'))] for i in range(5) for corner in corners}
 cases={'removed_support','separated_2mm','buried_2mm','lateral_contact_loss','partial_fixed_area_loss','support_contact_triangle_removed','part_contact_triangle_removed'}
 for j,n in zip(g['interfaces'],g['interface_negative_controls']):
  assert j['passed'] is True and abs(j['signed_gap_m'])<=T
  for k in ('covered_area_m2','part_nominal_patch_coverage_m2','support_nominal_patch_coverage_m2'):assert abs(j[k]-j['target_area_m2'])<=j['area_budget_m2']
  assert n['passed'] is True and set(n['cases'])==cases and all(x['rejected'] is True for x in n['cases'].values())
  assert n['contributing_triangle_removals'] and {x['role'] for x in n['contributing_triangle_removals']}=={'part','support'}
  assert all(r['rejected'] is True and r['lost_coverage_m2']>j['area_budget_m2'] for r in n['contributing_triangle_removals'])
  r=n['cases']['partial_fixed_area_loss']['measurement'];assert 0<r['covered_area_m2']<r['target_area_m2']-r['area_budget_m2']
 assert g['contact_graph']==dict(expected_pair_count=88,actual_pair_count=88,missing=[],unexpected=[],ground_reachable_components=48,disconnected=[])
 assert len(g['opposed_contacts'])==88 and g['ground_datum']['passed'] is True
 assert len(g['ground_datum']['feet'])==4 and all(r['passed'] and abs(r['bottom_z_m'])<=T for r in g['ground_datum']['feet'])
 assert set(g['ground_negative_controls'])=={f+'_'+s for f in BASES for s in ('raised_2mm','buried_2mm')}|{'whole_assembly_raised_2mm','whole_assembly_buried_2mm'} and all(g['ground_negative_controls'].values())
 assert len(g['observer_controls'])==4 and all(r['passed'] for r in g['observer_controls'])
 assert len(g['finite_ray_samples'])==110 and Counter(r['kind'] for r in g['finite_ray_samples'])==Counter(slot=72,louver=20,empty_cavity_floor=9,roof=9)
 for r,s in zip(g['finite_ray_samples'],RAY_SPECS):
  assert r['passed'] is True and all(r[k]==v for k,v in s.items())
  if s['expected_component'] is None:assert r['first_hit'] is None
  else:
   hit=r['first_hit'];assert hit and hit['component']==s['expected_component'] and hit['coincident_first_components']==[s['expected_component']] and abs(hit['distance_m']-s['expected_distance_m'])<=T
 assert len(g['first_impact_negative_controls'])==117 and all(r['rejected'] and r['sample_count']==len(r['samples'])>0 and all(s['passed'] is False for s in r['samples']) for r in g['first_impact_negative_controls'])
 assert g['recipe_hashes']==recipe_hashes()
 dependencies(g['recipe_hashes'],[SOURCE/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in HELPERS])

def main():
 guard();parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,default=safe_file('shelter_a.glb'));parser.add_argument('--report',type=Path,default=safe_file('completion-report.json'));args=parser.parse_args()
 model=args.model.resolve();target=args.report.resolve();assert model==safe_file('shelter_a.glb').resolve() and target==safe_file('completion-report.json').resolve()
 h=sha(model);assert sha(safe_file('shelter_b.glb'))==h
 required=[SOURCE/n for n in LOCAL]+[ROOT/p for p in HELPERS+AUDITORS]+[EXE]
 current={str(p):sha(p) for p in required}
 cmd=[sys.executable,'-B',str(SOURCE/'exported_checks.py'),'--model',str(model),'--report',str(safe_file('geometry-report.json'))]
 p=subprocess.run(cmd,capture_output=True,timeout=180);log=safe_file('geometry-verified.log');log.write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
 read=lambda name:json.loads(safe_file(name).read_text(encoding='utf8'))
 g=read('geometry-report.json');geometry(g)
 n=read('normal-report.json');assert n['pass'] is True and len(n['objects'])==48 and sum(o['triangles'] for o in n['objects'])==576
 assert all(o['pass'] is True and not o['degenerate_triangles'] and not o['bad_corner_normals'] and all(c['pass'] is True and c['signed_volume']>0 and not c['non_two_sided_edges'] and not c['inconsistent_edges'] for c in o['components']) for o in n['objects'])
 r=read('resource-report.json');assert r['status']=='pass' and r['meshes']==48 and r['primitives']==48 and not r['images'] and r['tangent_audit']['passed'] is True
 sources={s['path']:s['sha256'] for s in r['source_hashes']};dependencies(sources,[SOURCE/n for n in ('build.py','ownhelpers.py','exported_checks.py','geometry_complete.py','ownership.json')])
 a=read('auditor-receipt.json');assert a['passed'] is True and a['dependency_hashes_before']==a['dependency_hashes_after'] and len(a['runs'])==2
 dependencies(a['dependency_hashes_after'],[ROOT/p for p in AUDITORS]+[SOURCE/n for n in ('run_auditors.py','build.py','ownhelpers.py','exported_checks.py','geometry_complete.py','ownership.json')])
 for run in a['runs']:assert run['returncode']==0 and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256']
 d=read('determinism.json');assert d['passed'] is True and len(d['runs'])==2 and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2]
 dependencies(d['snapshots'][2],required)
 controls={}
 for name,mutant in [('empty',{}),('missing_convex_helper',{k:v for k,v in d['snapshots'][2].items() if identity(k)!=identity(ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')})]:
  try:dependencies(mutant,required);controls[name]=False
  except ValueError:controls[name]=True
  assert controls[name],name
 aliasmap={str(SOURCE/'build.py'):sha(SOURCE/'build.py'),'ferramentas\\louvered_weather_instrument_shelter\\build.py':sha(SOURCE/'build.py')}
 controls['absolute_relative_backslash_aliases']=len(dependencies(aliasmap,[SOURCE/'build.py']))==1
 aliasmap['ferramentas/louvered_weather_instrument_shelter/build.py']='0'*64
 try:dependencies(aliasmap,[SOURCE/'build.py']);controls['conflicting_alias_rejected']=False
 except ValueError:controls['conflicting_alias_rejected']=True
 assert all(controls.values())
 assert len({x['pid'] for x in d['runs']})==2 and d['output_sha256']==[h,h]
 for run in d['runs']:assert run['returncode']==0 and run['output_sha256']==h and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256'] and run['output_bytes']==safe_file(run['output']).stat().st_size
 manifest=read('render-report.json');assert manifest['status']=='complete' and manifest['source_sha256']==h
 assert set(manifest['images'])==VIEWS and set(manifest['view_records'])==VIEWS
 assert manifest['resolution']==[1100,1100] and manifest['samples']==32 and manifest['imported_meshes']==48 and manifest['engine']=='BLENDER_EEVEE'
 assert manifest['script_sha256']==sha(SOURCE/'render.py') and manifest['claim_sha256']==sha(guard())
 assert set(manifest['qa_report_hashes'])=={'geometry-report.json','resource-report.json','normal-report.json','determinism.json'}
 for name,digest in manifest['qa_report_hashes'].items():assert sha(safe_file(name))==digest,('Stale render gate',name)
 notes=read('visual-inspection.json');assert notes['model_sha256']==h and set(notes['views'])==VIEWS and notes['status']=='technical_inspection_complete'
 assert notes['reviewer_role']=='default CODE/QA worker; not independent parent or user aesthetic approval'
 inspected={}
 for name in sorted(VIEWS):
  v=manifest['view_records'][name];assert v['resolution']==[1100,1100] and v['samples']==32;png=safe_file(v['file']);assert v['file']==name+'.png' and v['sha256']==manifest['images'][name]==sha(png) and v['source_sha256']==h
  note=notes['views'][name];assert note['sha256']==v['sha256'] and note['inspected'] is True and len(note['observation'])>40
  with Image.open(png) as im:
   im.load();assert im.size==(1100,1100) and im.format=='PNG'
   stat=ImageStat.Stat(im.convert('RGB'));assert max(stat.stddev)>10
   pixel=dict(mode=im.mode,resolution=list(im.size),rgb_stddev=stat.stddev)
  if name!='detail':
   bounds=v['projected_assembly_bounds'];assert min(bounds['min'])>=.04 and max(bounds['max'])<=.96
  else:
   assert v['projection']=='ORTHO' and .6<=v['ortho_scale']<=.8 and v['target'][2]>1.4
   assert 'hidden' in v['crop_intent'] and note['opaque_contact_planes_visible'] is False
  inspected[name]=dict(file=png.name,sha256=v['sha256'],source_sha256=h,inspected=True,observation=note['observation'],decoded_pixels=pixel)
 for report in (g,n,r,a,d):assert report['sha256']==h
 execution=read('render-execution.json');assert execution['returncode']==0 and execution['source_sha256']==h and execution['script_sha256']==sha(SOURCE/'render.py') and sha(safe_file(execution['log']))==execution['log_sha256']
 assert execution['dependency_hashes_before']==execution['dependency_hashes_after'];dependencies(execution['dependency_hashes_after'],[SOURCE/'render.py',guard(),EXE])
 raw=model.read_bytes();length=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+length]);assert len(doc['materials'])==3 and len(doc['meshes'])==48 and not doc.get('images') and not doc.get('animations') and not doc.get('skins')
 base=read('protected-baseline.json');safety=read('safety-baseline.json');stop=Path(safety['stop_path']);assert stop.is_file() and sha(stop)==safety['stop_sha256'] and sha(guard())==safety['claim_sha256'] and sha(safe_file('protected-baseline.json'))==safety['broad_baseline_sha256']
 assert len(base)==339
 differences=[]
 for name,expected in base.items():
  path=Path(name);path=path if path.is_absolute() else ROOT/path;actual=sha(path) if path.is_file() else None
  if actual!=expected:differences.append(dict(path=name,expected_sha256=expected,observed_sha256=actual))
 baseline=dict(baseline_sha256=sha(safe_file('protected-baseline.json')),file_count=len(base),unchanged_count=len(base)-len(differences),differences=differences,passed=not differences,policy='Original broad baseline preserved, compared read-only. No restoration of concurrent changes.')
 safe_file('protected-baseline-reconciliation.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 history=OUT/'history-before-completion';old=json.loads((history/'geometry-partial-report.json').read_text(encoding='utf8'));assert old['sha256']==h and sha(history/'shelter_a.glb')==h and sha(history/'shelter_b.glb')==h
 historical=json.loads((history/'manifest.json').read_text(encoding='utf8'))
 for original,digest in historical.items():
  path=Path(original);archived=history/(('source-'+path.name) if path.parent==SOURCE else path.name);assert sha(archived)==digest
 assert current=={str(p):sha(p) for p in required} and sha(model)==h
 artifacts=['shelter_a.glb','shelter_b.glb','geometry-report.json','normal-report.json','resource-report.json','auditor-receipt.json','determinism.json','render-report.json','render-execution.json','visual-inspection.json','protected-baseline.json','protected-baseline-reconciliation.json','safety-baseline.json']+[v+'.png' for v in sorted(VIEWS)]
 counts=dict(meshes=48,triangles=576,materials=3,embedded_images=0,component_pairs=1128,interfaces=len(g['interfaces']),louver_end_interfaces=sum(j['kind']=='louver_end' for j in g['interfaces']),interface_mutation_cases=sum(len(x['cases']) for x in g['interface_negative_controls']),contributing_triangle_removal_cases=sum(len(x['contributing_triangle_removals']) for x in g['interface_negative_controls']),ground_mutation_cases=len(g['ground_negative_controls']),observer_controls=len(g['observer_controls']),dependency_controls=len(controls),finite_first_impact_samples=len(g['finite_ray_samples']),slot_clearance_samples=sum(x['kind']=='slot' for x in g['finite_ray_samples']),first_impact_mutation_cases=len(g['first_impact_negative_controls']),first_impact_mutation_samples=sum(x['sample_count'] for x in g['first_impact_negative_controls']),inspected_views=len(inspected))
 report=dict(passed=True,status='approved_offline_technical',sha256=h,artifact_hashes={name:sha(safe_file(name)) for name in artifacts},inspection=inspected,script_sha256=sha(Path(__file__)),geometry_execution=dict(command=cmd,returncode=p.returncode,log=log.name,log_sha256=sha(log)),counts=counts,dependency_controls=controls,current_dependency_hashes=current,world_bounds_m=g['world_bounds_m'],scope='Offline technical QA and exact four inspected reimported renders complete. Parent independent review, publication/browser/Godot/gameplay/aesthetic approval pending.',claim_sha256=sha(guard()),stop_preserved=True,history_files_preserved=len(historical),candidate_binary_unchanged=True,broad_baseline=baseline,recipe_changes=['No geometry, material or builder changes; original candidate retained byte-identical.','All 88 independently declared fixed nominal polygon contacts audited with required normal directions, location and full coverage. Both ends of all 20 inclined louvers tested individually.','All six apertures per wall sampled at three width positions; every ray tested against synthetic closure. Positive first impacts identify every louver, roof and raised floor.','Four current reimported EEVEE renders decoded and inspected by CODE/QA worker; independent parent and aesthetic review remain pending.'],limitations=g['limitations']+['Analytic scalar PBR only, no texture maps or complete UV/tangent basis.','Exterior eave close-up intentionally crops the rest of the asset. Hidden mating surfaces established by geometry, not visual access.','Same-environment repeatability; runtime libraries not independently inventoried.','Front louvered panel is statically closed, without operation or visibly unique door hardware. No meteorological or weatherproofing performance established.','Three overview images have complete projected bounds; detail intentionally cropped. Fine 32-sample EEVEE shading noise remains, no aesthetic approval implied.'],issues=['Mixar bundled add-ons emit SyntaxWarnings; required build, audit and render commands exited zero.','An initial render framing assertion correctly rejected a roof corner outside the 4 percent margin. Preserved in history-render-framing-red; corrected camera scale only, rerendered all views and reinspected exact final pixels.']+(['Protected-file differences observed outside task ownership; see broad_baseline. No files restored.'] if differences else []))
 target.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=True,status=report['status'],sha256=h,counts=counts,inspected_views=sorted(inspected),stop_preserved=True,broad_baseline_unchanged=not differences),indent=2))
 return 0
if __name__=='__main__':raise SystemExit(main())
