"""Fail-closed executed offline acceptance. No publication or engine operation."""
import argparse,json,re,struct,subprocess,sys
from pathlib import Path
from PIL import Image,ImageStat
from ownhelpers import guard,safe_file,sha,ROOT,OUT,SOURCE,LOCAL,HELPERS,AUDITORS,EXE,all_dependencies
from geometry_complete import JOBS,RAY_SPECS,EXPECTED,BASES,recipe_hashes,T
VIEWS={'whole','opposite','top','detail'}
def identity(path):
 p=Path(str(path).replace('\\','/'));return str((p if p.is_absolute() else ROOT/p).resolve()).replace('\\','/').casefold()
def dependencies(mapping,required):
 if not isinstance(mapping,dict) or not mapping:raise ValueError('Empty recipe')
 normalized={}
 for path,digest in mapping.items():
  k=identity(path)
  if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('Malformed digest')
  if k in normalized and normalized[k]!=digest:raise ValueError('Conflicting dependency aliases')
  normalized[k]=digest
 if {identity(p) for p in required}-set(normalized):raise ValueError('Missing required dependency')
 for path,digest in mapping.items():
  p=Path(str(path).replace('\\','/'));p=p if p.is_absolute() else ROOT/p
  if not p.is_file() or sha(p)!=digest:raise ValueError('Stale dependency '+str(p))
 return normalized

def geometry(g):
 assert g['passed'] is True and not g['errors'] and g['mesh_count']==17 and g['triangle_count']==220
 assert g['convex_count']==17 and not g['invalid_shapes'] and g['distinct_component_pairs_reconciled']==136
 assert g['inventory']==dict(passed=True,missing=[],extra=[])
 assert len(g['nominal_geometry'])==17 and {r['component'] for r in g['nominal_geometry']}==EXPECTED
 assert all(r['passed'] and r['max_vertex_deviation_m']<=T for r in g['nominal_geometry'])
 assert not g['positive_volume_intersections'] and not g['same_facing_exterior_coplanars']
 ids=lambda rows:{(j['kind'],j['part'],j['support']) for j in rows}
 assert len(JOBS)==len(g['interfaces'])==40 and ids(g['interfaces'])==ids(JOBS)==ids(g['interface_negative_controls'])
 cases={'removed_support','separated_2mm','buried_2mm','lateral_contact_loss','partial_fixed_area_loss','support_contact_triangle_removed','part_contact_triangle_removed'}
 for j,n in zip(g['interfaces'],g['interface_negative_controls']):
  assert j['passed'] is True and abs(j['signed_gap_m'])<=T
  for k in ('covered_area_m2','part_nominal_patch_coverage_m2','support_nominal_patch_coverage_m2'):assert abs(j[k]-j['target_area_m2'])<=j['area_budget_m2']
  assert n['passed'] is True and set(n['cases'])==cases and all(x['rejected'] is True for x in n['cases'].values())
  assert {x['role'] for x in n['contributing_triangle_removals']}=={'part','support'}
  assert all(r['rejected'] is True and r['lost_coverage_m2']>j['area_budget_m2'] for r in n['contributing_triangle_removals'])
  r=n['cases']['partial_fixed_area_loss']['measurement'];assert 0<r['covered_area_m2']<r['target_area_m2']-r['area_budget_m2']
 assert g['contact_graph']==dict(expected_pair_count=40,actual_pair_count=40,missing=[],unexpected=[],ground_reachable_components=17,disconnected=[])
 assert len(g['opposed_contacts'])==40 and g['ground_datum']['passed'] is True
 assert len(g['ground_datum']['feet'])==1 and all(r['passed'] and abs(r['bottom_z_m'])<=T for r in g['ground_datum']['feet'])
 assert len(g['ground_negative_controls'])==4 and all(g['ground_negative_controls'].values())
 assert len(g['observer_controls'])==3 and all(r['passed'] for r in g['observer_controls'])
 assert len(g['finite_ray_samples'])==len(RAY_SPECS)==69
 for r,s in zip(g['finite_ray_samples'],RAY_SPECS):
  assert r['passed'] is True and all(r[k]==v for k,v in s.items());hit=r['first_hit']
  assert hit and hit['component']==s['expected_component'] and hit['coincident_first_components']==[s['expected_component']] and abs(hit['distance_m']-s['expected_distance_m'])<=T
 assert len(g['first_impact_negative_controls'])==18
 assert all(r['rejected'] is True and r['sample_count']==len(r['samples'])>0 and all(s['passed'] is False for s in r['samples']) for r in g['first_impact_negative_controls'])
 assert g['recipe_hashes']==recipe_hashes();dependencies(g['recipe_hashes'],[SOURCE/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in HELPERS])

def main():
 guard();parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,default=safe_file('tomb_a.glb'));parser.add_argument('--report',type=Path,default=safe_file('completion-report.json'));args=parser.parse_args()
 model=args.model.resolve();target=args.report.resolve();assert model==safe_file('tomb_a.glb').resolve() and target==safe_file('completion-report.json').resolve()
 h=sha(model);assert sha(safe_file('tomb_b.glb'))==h
 required=all_dependencies();current={str(p):sha(p) for p in required}
 cmd=[sys.executable,'-B',str(SOURCE/'exported_checks.py'),'--model',str(model),'--report',str(safe_file('geometry-report.json'))]
 p=subprocess.run(cmd,capture_output=True,timeout=180);log=safe_file('geometry-verified.log');log.write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
 read=lambda name:json.loads(safe_file(name).read_text(encoding='utf8'))
 g=read('geometry-report.json');geometry(g)
 n=read('normal-report.json');assert n['pass'] is True and len(n['objects'])==17 and sum(o['triangles'] for o in n['objects'])==220
 assert all(o['pass'] is True and not o['degenerate_triangles'] and not o['bad_corner_normals'] and all(c['pass'] is True and c['signed_volume']>0 and not c['non_two_sided_edges'] and not c['inconsistent_edges'] for c in o['components']) for o in n['objects'])
 r=read('resource-report.json');assert r['status']=='pass' and r['meshes']==r['primitives']==17 and not r['images'] and r['tangent_audit']['passed'] is True
 dependencies({s['path']:s['sha256'] for s in r['source_hashes']},[SOURCE/n for n in ('build.py','ownhelpers.py','exported_checks.py','geometry_complete.py','ownership.json')])
 a=read('auditor-receipt.json');assert a['passed'] is True and a['dependency_hashes_before']==a['dependency_hashes_after'] and len(a['runs'])==2
 dependencies(a['dependency_hashes_after'],[ROOT/p for p in AUDITORS]+[EXE]+[SOURCE/n for n in ('run_auditors.py','build.py','ownhelpers.py','exported_checks.py','geometry_complete.py','ownership.json')])
 for run in a['runs']:assert run['returncode']==0 and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256']
 d=read('determinism.json');assert d['passed'] is True and len(d['runs'])==2 and len(d['snapshots'])==3 and d['snapshots'][0]==d['snapshots'][1]==d['snapshots'][2]
 dependencies(d['snapshots'][2],required);controls={}
 for name,mutant in [('empty',{}),('missing_convex_helper',{k:v for k,v in d['snapshots'][2].items() if identity(k)!=identity(ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')})]:
  try:dependencies(mutant,required);controls[name]=False
  except ValueError:controls[name]=True
 aliases={str(SOURCE/'build.py'):sha(SOURCE/'build.py'),'ferramentas\\cemetery_stone_chest_tomb\\build.py':sha(SOURCE/'build.py')}
 controls['absolute_relative_backslash_aliases']=len(dependencies(aliases,[SOURCE/'build.py']))==1
 aliases['ferramentas/cemetery_stone_chest_tomb/build.py']='0'*64
 try:dependencies(aliases,[SOURCE/'build.py']);controls['conflicting_alias_rejected']=False
 except ValueError:controls['conflicting_alias_rejected']=True
 assert all(controls.values()) and len({x['pid'] for x in d['runs']})==2 and d['output_sha256']==[h,h]
 for run in d['runs']:assert run['returncode']==0 and run['output_sha256']==h and run['log_bytes']>0 and sha(safe_file(run['log']))==run['log_sha256'] and run['output_bytes']==safe_file(run['output']).stat().st_size
 manifest=read('render-report.json');assert manifest['status']=='complete' and manifest['source_sha256']==h and set(manifest['images'])==set(manifest['view_records'])==VIEWS
 assert manifest['resolution']==[1100,1100] and manifest['samples']==32 and manifest['imported_meshes']==17 and manifest['engine']=='BLENDER_EEVEE'
 assert manifest['script_sha256']==sha(SOURCE/'render.py') and manifest['claim_sha256']==sha(guard())
 assert set(manifest['qa_report_hashes'])=={'geometry-report.json','resource-report.json','normal-report.json','determinism.json'}
 for name,digest in manifest['qa_report_hashes'].items():assert sha(safe_file(name))==digest,('Stale render gate',name)
 notes=read('visual-inspection.json');assert notes['model_sha256']==h and set(notes['views'])==VIEWS and notes['status']=='technical_inspection_complete'
 assert notes['reviewer_role']=='default CODE/QA worker; not independent parent or user aesthetic approval'
 inspected={}
 for name in sorted(VIEWS):
  v=manifest['view_records'][name];png=safe_file(v['file']);assert v['resolution']==[1100,1100] and v['samples']==32 and v['file']==name+'.png'
  assert v['sha256']==manifest['images'][name]==sha(png) and v['source_sha256']==h
  note=notes['views'][name];assert note['sha256']==v['sha256'] and note['inspected'] is True and len(note['observation'])>40
  with Image.open(png) as im:
   im.load();assert im.size==(1100,1100) and im.format=='PNG';stat=ImageStat.Stat(im.convert('RGB'));assert max(stat.stddev)>10
   pixel=dict(mode=im.mode,resolution=list(im.size),rgb_stddev=stat.stddev)
  if name!='detail':assert min(v['projected_assembly_bounds']['min'])>=.04 and max(v['projected_assembly_bounds']['max'])<=.96
  else:assert 'hidden' in v['crop_intent'] and note['opaque_contact_planes_visible'] is False
  inspected[name]=dict(file=png.name,sha256=v['sha256'],source_sha256=h,inspected=True,observation=note['observation'],decoded_pixels=pixel)
 for report in (g,n,r,a,d):assert report['sha256']==h
 execution=read('render-execution.json');assert execution['returncode']==0 and execution['source_sha256']==h and execution['script_sha256']==sha(SOURCE/'render.py') and sha(safe_file(execution['log']))==execution['log_sha256']
 assert execution['dependency_hashes_before']==execution['dependency_hashes_after'];dependencies(execution['dependency_hashes_after'],[SOURCE/'render.py',guard(),EXE])
 raw=model.read_bytes();length=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+length])
 assert len(doc['materials'])==1 and len(doc['meshes'])==17 and not doc.get('images') and not doc.get('animations') and not doc.get('skins')
 material=doc['materials'][0];pbr=material['pbrMetallicRoughness'];assert material['name']=='Warm gray matte mineral' and abs(pbr['roughnessFactor']-.88)<1e-6 and pbr.get('metallicFactor',1)==0
 assert all(abs(a-b)<1e-6 for a,b in zip(pbr['baseColorFactor'],(.38,.355,.315,1)))
 base=read('protected-baseline.json');safety=read('safety-baseline.json');stop=Path(safety['stop_path'])
 assert stop.is_file() and sha(stop)==safety['stop_sha256'] and sha(guard())==safety['claim_sha256']
 assert sha(safe_file('protected-baseline.json'))==safety['broad_baseline_sha256']=='8219d2dd00231bb678e066ed811291b5ea1ea93926c5f0b182ee7bc01fe0b1c1' and len(base)==345
 differences=[]
 for name,expected in base.items():
  path=Path(name);path=path if path.is_absolute() else ROOT/path;actual=sha(path) if path.is_file() else None
  if actual!=expected:differences.append(dict(path=name,expected_sha256=expected,observed_sha256=actual))
 baseline=dict(baseline_sha256=sha(safe_file('protected-baseline.json')),file_count=len(base),unchanged_count=len(base)-len(differences),differences=differences,passed=not differences,policy='Original 345-file broad baseline compared read-only, never replaced or restored.')
 safe_file('protected-baseline-reconciliation.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');assert baseline['passed'],differences
 history=OUT/'history-initial-candidate';historical=json.loads((history/'manifest.json').read_text(encoding='utf8'))
 for name,digest in historical.items():assert sha(history/name)==digest
 render_history=OUT/'history-initial-renders';render_historical=json.loads((render_history/'manifest.json').read_text(encoding='utf8'))
 for name,digest in render_historical.items():assert sha(render_history/name)==digest
 assert sha(history/'tomb_a.glb')==h and current=={str(p):sha(p) for p in required} and sha(model)==h
 artifacts=['tomb_a.glb','tomb_b.glb','geometry-report.json','normal-report.json','resource-report.json','auditor-receipt.json','determinism.json','render-report.json','render-execution.json','visual-inspection.json','protected-baseline.json','protected-baseline-reconciliation.json','safety-baseline.json']+[v+'.png' for v in sorted(VIEWS)]
 counts=dict(meshes=17,triangles=220,materials=1,embedded_images=0,component_pairs=136,mandatory_interfaces=len(g['interfaces']),interface_mutation_cases=sum(len(x['cases']) for x in g['interface_negative_controls']),contributing_triangle_removal_cases=sum(len(x['contributing_triangle_removals']) for x in g['interface_negative_controls']),ground_mutation_cases=len(g['ground_negative_controls']),observer_controls=len(g['observer_controls']),dependency_controls=len(controls),finite_first_impact_samples=len(g['finite_ray_samples']),first_impact_mutation_cases=len(g['first_impact_negative_controls']),first_impact_mutation_samples=sum(x['sample_count'] for x in g['first_impact_negative_controls']),inspected_views=len(inspected))
 report=dict(passed=True,status='approved_offline_technical',sha256=h,artifact_hashes={name:sha(safe_file(name)) for name in artifacts},inspection=inspected,script_sha256=sha(Path(__file__)),geometry_execution=dict(command=cmd,returncode=p.returncode,log=log.name,log_sha256=sha(log)),counts=counts,dependency_controls=controls,current_dependency_hashes=current,world_bounds_m=g['world_bounds_m'],scope='One original static stone chest tomb. Offline technical QA complete. No publication performed; independent parent and user aesthetic approval and Godot integration pending.',claim_sha256=sha(guard()),stop_preserved=True,history_files_preserved=len(historical)+len(render_historical),render_refinement='Initial four renders and recipe archived intact. Only lights changed: frontal key casts shadows, neutral fill/rear do not. Model and mineral material unchanged.',broad_baseline=baseline,limitations=g['limitations']+['Scalar analytic mineral PBR, zero texture maps; no complete UV/tangent basis claimed.','Three full projected-margin views and an intentional exterior detail crop. Opaque contact planes verified by geometry, not visible in pixels.','Same-environment repeatability; bundled libraries not independently inventoried.'],issues=['Mixar bundled add-ons emit SyntaxWarning, and material use_nodes emits DeprecationWarning; commands exit zero. No geometry errors.'])
 text=json.dumps(report,indent=2,allow_nan=False);target.write_text(text,encoding='utf8');persisted=json.loads(target.read_text(encoding='utf8'));assert persisted['passed'] is True and persisted['sha256']==h
 print(json.dumps(dict(passed=True,status=report['status'],sha256=h,counts=counts,stop_preserved=True,baseline_unchanged=baseline['unchanged_count']),indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
