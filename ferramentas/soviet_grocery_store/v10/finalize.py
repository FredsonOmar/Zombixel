"""Close handle-mount correction and both-side inspection on the exact GLB."""
from pathlib import Path
import hashlib,json,socket,subprocess
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 dest=BASE/'delivery-receipt.json'
 if dest.exists():raise FileExistsError(dest)
 model=BASE/'candidate/soviet_grocery_store_v10.glb';h=sha(model);meta=read(model.with_suffix('.asset.json'));qa=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json');render=read(BASE/'renders/render-manifest.json');browser=read(BASE/'review/browser-validation.json');visibility=read(BASE/'glass-visibility-check.json');state=read(BASE/'review/review-session.json');board=read(BASE/'boards/board-manifest.json');views=read(BASE/'review/both-sides-and-mount.json')
 assert h==meta['sha256']==qa['sha256']==repeat['candidate_sha256']==repeat['rebuild_sha256']==render['sha256']==visibility['model_sha256']==state['sha256']==board['model_sha256']
 assert qa['passed'] and qa['tests']==10 and repeat['byte_identical'] and visibility['passed']
 assert views['inside'][2]<views['outside'][2]
 assert browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert {r['mode'] for r in browser['results']}=={'close','crash'} and all(r['listener_closed'] and r['launcher_exit']==0 and r['sha256']==h for r in browser['results'])
 assert state['closed_at'];sock=socket.socket();sock.settimeout(1);assert sock.connect_ex(('127.0.0.1',state['port']))!=0;sock.close()
 p=subprocess.run(['C:/Windows/System32/tasklist.exe','/FI','PID eq '+str(state['browser_pid']),'/FO','CSV','/NH'],capture_output=True);assert p.returncode==0 and ('"'+str(state['browser_pid'])+'"').encode() not in p.stdout
 images=[]
 for item in render['images']:
  p=BASE/'renders'/item['image'];assert sha(p)==item['image_sha256'];images.append(p)
 images.extend([BASE/'review/glass-outside.png',BASE/'review/glass-inside.png',BASE/'review/browser-hero.png',BASE/'review/browser-roof.png',BASE/'review/browser-rear.png',ROOT/board['board']])
 assert sha(ROOT/board['board'])==board['sha256']
 for item in board['inputs']:assert sha(ROOT/item['source'])==item['sha256']
 for p in images:
  with Image.open(p) as im:im.load()
 assert sha(ROOT/'output/soviet-grocery-store/v9-glass/candidate/soviet_grocery_store_v9.glb')==meta['baseline_sha256']
 sources=[HERE/'build.py',HERE/'revision.json',ROOT/'ferramentas/soviet_housing/validate.py'];recipe=BASE/'recipe';recipe.mkdir();records=[]
 for p in sources:
  q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes());records.append({'source':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 deps=[HERE/'verify.py',HERE/'render.py',HERE/'review.py',HERE/'verify_browser.cjs',HERE/'check_visibility.py',HERE/'make_board.py',ROOT/'ferramentas/soviet_grocery_store/v9/render.py',ROOT/'ferramentas/soviet_grocery_store/v9/review.py',ROOT/'ferramentas/soviet_grocery_store/v9/verify_browser.cjs',ROOT/'ferramentas/soviet_grocery_store/v3/render.py',ROOT/'ferramentas/soviet_grocery_store/v5/review.py',ROOT/'ferramentas/soviet_grocery_store/review.py',ROOT/'ferramentas/soviet_grocery_store/verify_browser.cjs',ROOT/'ferramentas/review_glock19.py',ROOT/'ferramentas/catalog_ui/viewer.js',ROOT/'ferramentas/catalog_ui/viewer.html',ROOT/'Revisar mercearia puxador v10.vbs']
 result={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':qa['statistics'],'focused_tests':10,'mount_contact':'Pull and both mounts moved only along X; complete mount widths contained in metal leaf stile; two actual face rays and depth overlap pass. Height/depth, shape, UV/normals/tangents and materials exact.','glass':'Optical pane geometry/material remains byte-exact. Outside selected ray passes glass and hits distant original rear plaster wall; inside oblique selected ray passes glass and hits existing exterior rail. Both viewer controls exercised; no interior authoring or wall removal.','visibility_checks':visibility['checks'],'viewer':'Real launcher close/crash, optical probe, orbit/zoom and both sides passed. Initial front-inside view had blank exterior background; complete capture and adapter retained in review-initial-frontal-inside. Final oblique view shows actual exterior rail through pane.','human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized_or_performed','regression':'Previously started v9 general run is separate; no new native Godot material/door integration or native acceptance claimed.','producer_sources':records,'qa_presentation_dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in deps],'inspected_images':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in images]}
 dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'model_sha256':h,'focused_tests':10,'glass_visibility_passed':True,'both_sides_tested':True,'viewer_closed':True,'images_decoded':len(images)}))
