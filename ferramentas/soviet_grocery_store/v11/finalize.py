"""Bind ten transparent sheets, exact local cuts and exhaustive class evidence."""
from pathlib import Path
import hashlib,json,socket,subprocess
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 destination=BASE/'delivery-receipt.json'
 if destination.exists():raise FileExistsError(destination)
 model=BASE/'candidate/soviet_grocery_store_v11.glb';h=sha(model);meta=read(model.with_suffix('.asset.json'));qa=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json');render=read(BASE/'renders/render-manifest.json');browser=read(BASE/'review/browser-validation.json');pixels=read(BASE/'optical-pixel-checks.json');state=read(BASE/'review/review-session.json');board=read(BASE/'boards/board-manifest.json');probe=read(BASE/'review/glass-import-probe.json');geometry=read(BASE/'geometry-a/geometry-report.json')
 assert h==meta['sha256']==qa['sha256']==repeat['candidate_sha256']==repeat['rebuild_sha256']==render['sha256']==state['sha256']==board['model_sha256']
 assert qa['passed'] and qa['tests']==11 and repeat['byte_identical'] and repeat['geometry_byte_identical']
 assert repeat['geometry_sha256']==geometry['sha256']==repeat['geometry_repeat_sha256']==meta['geometry_input_sha256']
 assert meta['glass_sheets']==10 and meta['glass_triangles']==20 and meta['glass_material_users']==7
 assert all(x['blocked']==0 and x['samples']==81 for x in qa['aperture_samples'].values()) and len(qa['aperture_samples'])==4
 assert pixels['passed'] and {x['id'] for x in pixels['controls']}=={'front-1','front-2','front-3','side','entry'}
 assert len(probe)==7 and sum(x['triangles'] for x in probe)==20 and all(x['physical'] and x['transmission']==1 and not x['painted'] and x['env'] for x in probe)
 assert len(render['glass_import_probe'])==7 and all(x['transmission']==1 for x in render['glass_import_probe'])
 assert browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert {r['mode'] for r in browser['results']}=={'close','crash'} and all(r['listener_closed'] and r['launcher_exit']==0 and r['sha256']==h for r in browser['results'])
 views=read(BASE/'review/window-class-views.json');assert {v['view'] for v in views}=={'display-outside','display-inside','side-outside','side-inside'}
 assert state['closed_at'];s=socket.socket();s.settimeout(1);assert s.connect_ex(('127.0.0.1',state['port']))!=0;s.close()
 p=subprocess.run(['C:/Windows/System32/tasklist.exe','/FI','PID eq '+str(state['browser_pid']),'/FO','CSV','/NH'],capture_output=True);assert p.returncode==0 and ('"'+str(state['browser_pid'])+'"').encode() not in p.stdout
 images=[]
 for item in render['images']:
  p=BASE/'renders'/item['image'];assert sha(p)==item['image_sha256'];images.append(p)
 for item in board['inputs']:assert sha(ROOT/item['path'])==item['sha256']
 assert sha(ROOT/board['board'])==board['sha256'];images.append(ROOT/board['board'])
 for name in ('display-outside','display-inside','side-outside','side-inside','glass-outside','glass-inside','browser-hero','browser-roof','browser-rear'):images.append(BASE/'review'/(name+'.png'))
 for p in images:
  with Image.open(p) as image:image.load()
 for row in pixels['controls']:
  stem='qa-transmission' if row['id']=='entry' else 'qa-'+row['id']
  for mode in ('on','off'):assert sha(BASE/'review'/(stem+'-'+mode+'.png'))==row[mode+'_sha256']
 protected={'output/soviet-grocery-store/v10-pull-metal/candidate/soviet_grocery_store_v10.glb':'af3fb0c079430226f45d5f6397a4b33140c2f6413f23eb50b41145341c28bfdb','output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb':'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7','assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb':'883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8'}
 for name,value in protected.items():assert sha(ROOT/name)==value
 sources=[HERE/'open_apertures.py',HERE/'build.py',HERE/'revision.json',ROOT/'ferramentas/soviet_housing/validate.py'];recipe=BASE/'recipe';recipe.mkdir();source_records=[]
 for p in sources:
  q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes());source_records.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 deps=[HERE/'verify.py',HERE/'render.py',HERE/'review.py',HERE/'verify_browser.cjs',HERE/'check_optical_pixels.py',HERE/'make_board.py',ROOT/'ferramentas/soviet_grocery_store/v10/review.py',ROOT/'ferramentas/soviet_grocery_store/v10/verify_browser.cjs',ROOT/'ferramentas/soviet_grocery_store/v9/render.py',ROOT/'ferramentas/soviet_grocery_store/v9/review.py',ROOT/'ferramentas/soviet_grocery_store/v9/verify_browser.cjs',ROOT/'ferramentas/soviet_grocery_store/v3/render.py',ROOT/'ferramentas/soviet_grocery_store/v5/review.py',ROOT/'ferramentas/soviet_grocery_store/review.py',ROOT/'ferramentas/soviet_grocery_store/verify_browser.cjs',ROOT/'ferramentas/review_glock19.py',ROOT/'ferramentas/catalog_ui/viewer.js',ROOT/'ferramentas/catalog_ui/viewer.html',ROOT/'Revisar mercearia todos vidros v11.vbs']
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':qa['statistics'],'glass_inventory':{'entrance_sheets':6,'display_sheets':3,'side_sheets':1,'total_sheets':10,'triangles':20,'material_primitive_users':7},'focused_tests':11,'aperture_samples':qa['aperture_samples'],'optical_controls':pixels['controls'],'geometry_delta':{'removed_triangles':qa['removed_triangles'],'added_triangles':qa['added_triangles'],'net_triangles':qa['added_triangles']-qa['removed_triangles'],'scope':'Only two planar faces of each of four opaque backing shells and the left wall behind its existing window; rectangular footprints, outside fragments retained, inward reveals added.'},'repeatability':'Geometry generation and material-assignment rebuilds separately byte-identical.','preservation':'All old materials/images byte-exact, all unrelated oriented triangle-corner records exact including entry pull, frames/grilles, notices and accepted sign. Historical opaque material names and unused bitmap retained but no active sheet uses them.','visual_assessment':'All four window class views outside/inside inspected. Side exterior sees existing empty shell/floor; inside shows exterior through grilles. Offline dark cavity views are illumination/occlusion, not opaque glass; real transmission proven separately. No interior, furnishings or hidden construction added beyond local aperture reveals.','human_visual_acceptance':'pending','native_engine_integration':'not_performed_or_authorized','viewer_lifecycle':'Real launcher, orbit/zoom, all category views, optical import, normal-close and exact-owned-browser crash passed; listener closed.','earlier_evidence':'Delegated geometry attempt failed at provider before producing files; parent authored geometry locally. Initial QA had a nested quote syntax error before launch (browser.log), corrected adapter passed. Initial complete viewer run and narrow inside framing retained under review-initial-inside-crop; final captures use wider inside camera and all-window optical controls, same GLB.','producer_dependencies':source_records,'qa_presentation_dependencies':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in deps],'protected_files':protected,'inspected_images':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in images]}
 destination.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'all_glass_sheets':10,'focused_tests':11,'unblocked_samples':sum(x['samples'] for x in qa['aperture_samples'].values()),'optical_controls':len(pixels['controls']),'viewer_closed':True,'decoded_delivery_images':len(images)}))
