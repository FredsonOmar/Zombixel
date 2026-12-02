"""Finalize actual v15 model, controlled captures, profiles and owned viewer."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,socket
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v15-storefront'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 dest=BASE/'delivery-receipt.json'
 if dest.exists():raise FileExistsError(dest)
 model=BASE/'candidate-a/soviet_grocery_store_v15.glb';h=sha(model);meta=read(model.with_suffix('.asset.json'));qa=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json');browser=read(BASE/'review/browser-validation.json');pixels=read(BASE/'optical-pixel-checks.json');boards=read(BASE/'boards/board-manifest.json');before=read(BASE/'renders-before/render-manifest.json');after=read(BASE/'renders-after/render-manifest.json');native=read(BASE/'renders-after/imported-materials.json');state=read(BASE/'review/review-session.json')
 assert h==meta['sha256']==qa['sha256']==repeat['sha256']==repeat['rebuilt_sha256']==boards['model_sha256']==after['sha256']==state['sha256']
 assert qa['passed'] and qa['tests']==9 and repeat['passed'] and repeat['independent_full_authoring_and_merge']
 assert repeat['raw_parts_sha256']==repeat['repeated_raw_parts_sha256']==meta['raw_parts_sha256']==sha(BASE/'frame-parts-a/raw_parts.glb')
 assert meta['added_triangles']==324 and len(meta['added_node_names'])==27 and meta['reassigned_triangles']==1620 and meta['triangles']==35150 and meta['images']==23
 assert meta['baseline_sha256']==before['sha256']==boards['baseline_sha256']=='d189c96ead6ff0b51e164984f45a5ab7f00a82baa58ea6cd02ecddff676befeb'
 a={x['image']:x for x in before['images']};b={x['image']:x for x in after['images']};assert set(a)==set(b)=={'storefront-front.png','frame-close.png','exterior-context.png','storefront-inside.png'}
 assert before['renderer_sha256']==after['renderer_sha256']==sha(HERE/'render.py');assert read(BASE/'renders-before/presentation.json')==read(BASE/'renders-after/presentation.json')
 for name in a:
  for field in ('camera','target','lens','shift','projected_model_aabb'):assert a[name][field]==b[name][field]
 assert len(native)==4 and any(m['name']=='V9 Entrance clear optical glass' and m['transmission']==1 for m in native)
 assert {m['name'] for m in native if m['name'].startswith('V15')}=={'V15 Storefront retained main frame light gray','V15_Bead_Aged_Gray','V15_Bead_Light_Gray'}
 assert browser['glass_sheets']==10 and browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert {x['mode'] for x in browser['results']}=={'close','crash'} and all(x['sha256']==h and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
 assert pixels['passed'] and {x['id'] for x in pixels['controls']}=={'front-1','front-2','front-3','side','entry'}
 spec=importlib.util.spec_from_file_location('owned_profile_check',HERE.parent/'v12/finalize.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);assert state['closed_at'];old.assert_profile_closed(state);s=socket.socket();s.settimeout(1);assert s.connect_ex(('127.0.0.1',state['port']))!=0;s.close()
 images=set()
 for directory,report in (('renders-before',before),('renders-after',after)):
  for x in report['images']:
   p=BASE/directory/x['image'];assert sha(p)==x['image_sha256'];images.add(p)
 for x in boards['boards']:
  p=ROOT/x['board'];assert sha(p)==x['sha256'];images.add(p)
  for source in x['inputs']:assert sha(ROOT/source['path'])==source['sha256']
 for directory in ('presentation-test-a','presentation-test-c'):
  report=read(BASE/directory/'render-manifest.json');assert report['sha256']==meta['baseline_sha256']
  for x in report['images']:
   p=BASE/directory/x['image'];assert sha(p)==x['image_sha256'];images.add(p)
 for name in ('display-outside','display-inside','interior-room','interior-back','glass-outside','glass-inside','side-outside','side-inside','browser-front','browser-hero','browser-roof','browser-rear'):images.add(BASE/'review'/(name+'.png'))
 for x in pixels['controls']:
  stem='qa-transmission' if x['id']=='entry' else 'qa-'+x['id']
  for mode in ('on','off'):
   p=BASE/'review'/(stem+'-'+mode+'.png');assert sha(p)==x[mode+'_sha256'];images.add(p)
 for p in images:
  with Image.open(p) as image:image.load()
 protected={'output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.glb':meta['baseline_sha256'],'output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb':'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7','assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb':'883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8'}
 for name,value in protected.items():assert sha(ROOT/name)==value
 assert sha(ROOT/'references/soviet-grocery-store/user-reference.png')=='a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416'
 inherited=read(ROOT/'output/soviet-grocery-store/v13-exterior-finish/delivery-receipt.json')['source_snapshot'];sources=set(HERE.glob('*.py'))|set(HERE.glob('*.cjs'))|set(HERE.glob('*.json'))|{ROOT/x['path'] for x in inherited}|{ROOT/'ferramentas/soviet_grocery_store/v14/review.py',ROOT/'ferramentas/soviet_grocery_store/v14/verify_browser.cjs',ROOT/'Revisar mercearia vitrines v15.vbs',BASE/'probe_sky.py'}
 recipe=BASE/'recipe';recipe.mkdir();source_records=[]
 for p in sorted(sources):
  assert p.name!='ownership.json';q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);source_records.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 evidence=['preservation.json','repeatability.json','baseline-red.json','optical-pixel-checks.json','frame-selection-preflight.json','frame-parts-a/parts.json','frame-parts-a/validation.json','renders-before/render-manifest.json','renders-after/render-manifest.json','renders-after/imported-materials.json','renders-after/presentation.json','review/browser-validation.json','review/review-session.json','review/glass-import-probe.json','boards/board-manifest.json','presentation-test-a/presentation-control.json','presentation-test-c/presentation-control.json']
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':qa['statistics'],'focused_tests':9,'old_frame_triangles_reassigned':1620,'new_profile_parts':27,'new_profile_triangles':324,'preservation':'All original geometry/corner attributes exact except material reassignment of precisely fifteen storefront frame solids. All old materials/images/resource definitions retained; original white interior/glass/sign/pull/grilles/paint and excluded side tube/lamp unchanged.','actual_native_reimport':native,'presentation':read(BASE/'renders-after/presentation.json'),'optical_controls':pixels['controls'],'visual_assessment':'Lighter frames read more clearly, nested inner beads are restrained. Same-light frame A/B shows localized gain; section still authoral and much simpler than reference. Desaturated sky adds actual renderer reflections, mainly helpful obliquely; frontal interior remains dark. Do not mark black-plate appearance globally solved or claim a change to glass optics. Existing fluorescent strips were retained, not new reflection artwork. Browser uses its separate inherited inspection light, not the native sky.','remaining':['Frontal glass appearance still needs user review; actual far wall retained, no furniture/fake shelf image added.','Grilles and concrete/remaining facade discrepancies were not refined in this pass.','Exact profile sections, mechanisms and real-world dimensions are not established.'],'human_visual_acceptance':'pending','native_Godot_integration':'not_performed_or_authorized','canonical_asset_replaced':False,'viewer':'Real VBS, current hash, all inherited views/optical import, orbit/zoom, normal-close and exact-owned-browser crash passed; profile/listener closed.','failed_study':'Sky trial B failed installed API guard after the original-light capture; source/log retained. Actual installed node RNA exposed MULTIPLE_SCATTERING and aerosol_density, used in completed C; no model change to accommodate presentation. Uniform-world A and original-light controls retained.','recipe':source_records,'evidence':[{'path':(BASE/x).relative_to(ROOT).as_posix(),'sha256':sha(BASE/x)} for x in evidence],'decoded_evidence_images':len(images),'protected_sha256':protected}
 dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'tests':9,'parts':27,'added_triangles':324,'decoded_images':len(images),'owned_viewer_closed':True}))
