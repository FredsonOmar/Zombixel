"""Bind actual optical material/import/render/control tests to the final GLB."""
from pathlib import Path
import hashlib,json,socket,subprocess
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v9-glass'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 dest=BASE/'delivery-receipt.json'
 if dest.exists():raise FileExistsError(dest)
 model=BASE/'candidate/soviet_grocery_store_v9.glb';h=sha(model)
 meta=read(model.with_suffix('.asset.json'));check=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json');render=read(BASE/'renders/render-manifest.json');browser=read(BASE/'review/browser-validation.json');probe=read(BASE/'review/glass-import-probe.json');pixels=read(BASE/'optical-pixel-check.json');state=read(BASE/'review/review-session.json')
 assert h==meta['sha256']==check['sha256']==repeat['candidate_sha256']==repeat['rebuild_sha256']==render['sha256']==state['sha256']
 assert check['passed'] and check['tests']==10 and repeat['byte_identical'] and pixels['passed']
 assert len(probe)==6 and all(p['physical'] and p['transmission']==1 and p['ior']==1.5 and not p['painted'] and p['env'] for p in probe)
 assert len(render['glass_import_probe'])==6 and all(p['transmission']==1 and p['metallic']==0 for p in render['glass_import_probe'])
 assert browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert {r['mode'] for r in browser['results']}=={'close','crash'} and all(r['listener_closed'] and r['launcher_exit']==0 and r['sha256']==h for r in browser['results'])
 assert state['closed_at'];sock=socket.socket();sock.settimeout(1);assert sock.connect_ex(('127.0.0.1',state['port']))!=0;sock.close()
 p=subprocess.run(['C:/Windows/System32/tasklist.exe','/FI','PID eq '+str(state['browser_pid']),'/FO','CSV','/NH'],capture_output=True);assert p.returncode==0 and ('"'+str(state['browser_pid'])+'"').encode() not in p.stdout
 images=[]
 for item in render['images']:
  p=BASE/'renders'/item['image'];assert sha(p)==item['image_sha256'];images.append(p)
 images+=sorted((BASE/'review').glob('*.png'))
 for p in images:
  with Image.open(p) as im:im.load()
 assert sha(BASE/'review/qa-transmission-on.png')==pixels['on_sha256'];assert sha(BASE/'review/qa-transmission-off.png')==pixels['off_sha256']
 assert sha(ROOT/'output/soviet-grocery-store/v8-entrance/candidate-c/soviet_grocery_store_v8.glb')==meta['baseline_sha256']
 sources=[HERE/'build.py',HERE/'revision.json',ROOT/'ferramentas/soviet_housing/validate.py']
 recipe=BASE/'recipe';recipe.mkdir()
 records=[]
 for p in sources:
  target=recipe/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes());records.append({'source':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':target.relative_to(ROOT).as_posix()})
 deps=[HERE/'verify.py',HERE/'render.py',HERE/'review.py',HERE/'verify_browser.cjs',HERE/'check_optical_pixels.py',ROOT/'ferramentas/soviet_grocery_store/v3/render.py',ROOT/'ferramentas/soviet_grocery_store/v5/review.py',ROOT/'ferramentas/soviet_grocery_store/review.py',ROOT/'ferramentas/soviet_grocery_store/verify_browser.cjs',ROOT/'ferramentas/review_glock19.py',ROOT/'ferramentas/catalog_ui/viewer.js',ROOT/'ferramentas/catalog_ui/viewer.html',ROOT/'Revisar mercearia vidro v9.vbs']
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':check['statistics'],'focused_checks':10,'optical_pixel_control':pixels['checks'],'optical_import_verified':['Mixar/Cycles Principled Transmission Weight','Three.js GLTFLoader MeshPhysicalMaterial'],'preserved':'BIN chunk and unrelated JSON resources exact; only one dedicated material changed and the 12-triangle artificial backing removed. Six panes, door frame, pull, applied notices and approved sign retained.','interior':'User explicitly excluded interior content; no interior modeled. Existing empty shell can be seen through panes.','viewer_presentation':'Neutral procedural studio envMap only on glass, no copied photographed reflections; glass excluded from ordinary opaque shadow-map pass. Scene geometry/lighting outside that local adapter unchanged.','diagnostic_target':'Temporary red/blue board existed only in QA page and was removed; not in delivered GLB. Transmission-on/off images prove visibility through glass; not physical calibration.','human_visual_acceptance':'pending','engine_integration':'not_performed_or_authorized','limitations':'Only the six entrance panes changed. Native Godot material/import/runtime and dynamic breakage/opening not verified or implemented.','first_browser_attempt':'Local observer used GLB names with spaces but GLTFLoader runtime names contain underscores. First evidence archived in review-first-attempt; corrected lookup and repeated full launcher QA on unchanged GLB passed.','producer_sources':records,'qa_presentation_dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in deps],'inspected_images':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in images]}
 dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'checks':10,'six_panes_imported':True,'transmission_pixels_passed':True,'viewer_cleanup':True,'images_decoded':len(images)}))
