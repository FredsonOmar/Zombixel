"""Bind actual white-interior model, preserved outside, images and real QA."""
from pathlib import Path
import hashlib,json,socket,shutil,os,psutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v12-white-interior'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def assert_profile_closed(state):
 # An archived PID was subsequently reused by an unrelated cmd.exe. Never
 # identify browser ownership, or stop a process, by that bare PID alone.
 profile=os.path.normcase(os.path.abspath(state['profile']))
 for process in psutil.process_iter(['name']):
  if (process.info['name'] or '').lower() not in ('msedge.exe','chrome.exe','chromium.exe'):continue
  try:args=process.cmdline()
  except psutil.NoSuchProcess:continue
  for i,arg in enumerate(args):
   value=arg.split('=',1)[1] if arg.startswith('--user-data-dir=') else args[i+1] if arg=='--user-data-dir' and i+1<len(args) else None
   if value is not None and os.path.normcase(os.path.abspath(value.strip('"')))==profile:raise RuntimeError('Owned browser profile is still active: '+str(process.pid))
if __name__=='__main__':
 dest=BASE/'delivery-receipt.json'
 if dest.exists():raise FileExistsError(dest)
 model=BASE/'candidate-a/soviet_grocery_store_v12.glb';h=sha(model);meta=read(model.with_suffix('.asset.json'));qa=read(BASE/'preservation-final-c.json');repeat=read(BASE/'repeatability.json');render=read(BASE/'renders/render-manifest.json');browser=read(BASE/'review-a/browser-validation.json');board=read(BASE/'boards/board-manifest.json');controls=read(BASE/'observer-controls.json');optical=read(BASE/'optical-pixel-checks.json');native=read(BASE/'renders/white-material-native-probe.json')
 assert h==meta['sha256']==qa['sha256']==repeat['candidate_sha256']==repeat['rebuilt_sha256']==render['sha256']==board['model_sha256']
 assert qa['passed'] and qa['tests']==12 and repeat['passed'] and controls['passed'] and len(controls['negative_controls'])==2 and all(c['rejected'] for c in controls['negative_controls']) and controls['unmodified_GREEN']
 assert optical['passed'] and {c['id'] for c in optical['controls']}=={'front-1','front-2','front-3','side','entry'}
 assert len(native)==4 and all(x['material']=='Textured weathered mineral plaster' for x in native)
 assert browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors'] and browser['glass_sheets']==10
 assert {r['mode'] for r in browser['results']}=={'close','crash'} and all(r['listener_closed'] and r['launcher_exit']==0 and r['sha256']==h for r in browser['results'])
 for directory in ('review-a','before-neutral','review-original-green-ground-light'):
  state=read(BASE/directory/'review-session.json');assert state['closed_at'];s=socket.socket();s.settimeout(1);assert s.connect_ex(('127.0.0.1',state['port']))!=0;s.close()
  assert_profile_closed(state)
 images=[]
 for item in render['images']:
  p=BASE/'renders'/item['image'];assert sha(p)==item['image_sha256'];images.append(p)
 for item in board['sources']:assert sha(ROOT/item['path'])==item['sha256']
 assert sha(ROOT/board['board'])==board['sha256'];images.append(ROOT/board['board'])
 for stem in ('display-inside','display-outside','side-inside','side-outside','glass-inside','glass-outside','interior-room','interior-back','browser-front','browser-roof','browser-rear','browser-hero'):images.append(BASE/'review-a'/(stem+'.png'))
 for row in optical['controls']:
  stem='qa-transmission' if row['id']=='entry' else 'qa-'+row['id']
  for mode in ('on','off'):
   p=BASE/'review-a'/(stem+'-'+mode+'.png');assert sha(p)==row[mode+'_sha256'];images.append(p)
 for p in images:
  with Image.open(p) as image:image.load()
 protected={'output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.glb':'742056b3331adf0e1c73988acd445c35b82901462b5d1210907f6e151bb20ae1','output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb':'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7','assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb':'883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8'}
 for name,value in protected.items():assert sha(ROOT/name)==value
 sources=sorted(HERE.glob('*.py'))+sorted(HERE.glob('*.json'))+sorted(HERE.glob('*.cjs'))
 deps=['ferramentas/soviet_grocery_store/v11/open_apertures.py','ferramentas/soviet_grocery_store/v11/check_optical_pixels.py','ferramentas/soviet_grocery_store/v11/review.py','ferramentas/soviet_grocery_store/v11/verify_browser.cjs','ferramentas/soviet_grocery_store/v10/review.py','ferramentas/soviet_grocery_store/v10/verify_browser.cjs','ferramentas/soviet_grocery_store/v9/review.py','ferramentas/soviet_grocery_store/v9/verify_browser.cjs','ferramentas/soviet_grocery_store/v5/review.py','ferramentas/soviet_grocery_store/review.py','ferramentas/soviet_grocery_store/verify_browser.cjs','ferramentas/soviet_grocery_store/v3/render.py','ferramentas/soviet_housing/validate.py','ferramentas/review_glock19.py','ferramentas/catalog_ui/viewer.js','ferramentas/catalog_ui/viewer.html','Revisar mercearia interior branco v12.vbs']
 recipe=BASE/'recipe';recipe.mkdir();source_records=[]
 for p in sources+[ROOT/x for x in deps]:
  q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);source_records.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 evidence=['preservation-final-c.json','repeatability.json','observer-controls.json','optical-pixel-checks.json','renders/render-manifest.json','renders/white-material-native-probe.json','review-a/browser-validation.json','review-a/review-session.json','review-a/glass-import-probe.json','boards/board-manifest.json']
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':qa['statistics'],'focused_tests':qa['tests'],'same_white_material':meta['reused_material'],'preservation':'All original materials/images/resources retained. Inside structural faces reuse the existing white slot. Exterior broad red faces, glass/metal/pull/notices/sign unchanged. Planar splits retain oriented coverage within declared FLOAT budget; no shell volume or layout added.','surface_delta':{'removed_records':qa['removed_records'],'added_records':qa['added_records'],'net_triangles':qa['added_records']-qa['removed_records']},'actual_native_reimport':native,'optical_controls':optical['controls'],'negative_observer_controls':controls,'viewer':'Real VBS launcher, all inside/outside views, orbit/zoom, normal close and owned-browser crash passed. All owned listeners closed.','visual_assessment':'Final comparison board and inside-front, inside-room, inside-back and exterior viewer views inspected. Native Cycles interior renders inspected but dark under retained exterior studio lights; four native first-hit checks confirm white. Neutral-ground-bounce viewer used for visible before/after; same camera/light on both sides of board.','inspection_light':board['inspection_light'],'human_visual_acceptance':'pending','native_godot_integration':'not_performed_or_authorized','canonical_asset_replaced':False,'historical_attempts':'first-clip-attempt retains boundary-duplication guard failure before export. preservation.json, preservation-final.json, preservation-final-b.json and logs retain observer failures; corrected overlap-multiplicity observer passed preservation-final-c and deliberate missing/duplicate-face negative controls. Candidate-a model bytes never changed after initial valid build.','source_snapshot':source_records,'evidence':[{'path':(BASE/x).relative_to(ROOT).as_posix(),'sha256':sha(BASE/x)} for x in evidence],'decoded_delivery_images':len(images),'protected_sha256':protected}
 dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'focused_tests':qa['tests'],'native_white_probes':len(native),'glass_sheets':browser['glass_sheets'],'decoded_images':len(images),'viewer_closed':True}))
