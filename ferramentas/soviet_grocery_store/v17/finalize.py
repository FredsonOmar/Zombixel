"""Immutable evidence binding for the concrete-only staged derivative."""
from pathlib import Path
import hashlib,json,shutil,socket
from PIL import Image
import psutil
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v17-concrete';MODEL=BASE/'candidate-c/soviet_grocery_store_v17.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 receipt=BASE/'delivery-receipt.json';recipe=BASE/'recipe'
 if receipt.exists() or recipe.exists():raise FileExistsError('Immutable final destinations occupied')
 meta=load(MODEL.with_suffix('.asset.json'));check=load(BASE/'preservation-c.json');repeat=load(BASE/'repeatability-c.json');browser=load(BASE/'review/browser-validation.json');session=load(BASE/'review/review-session.json');boards=load(BASE/'boards/board-manifest.json');optical=load(BASE/'optical-pixel-checks.json');digest=sha(MODEL)
 assert digest==meta['sha256']==check['sha256']==repeat['sha256']==repeat['rebuilt_sha256']==session['sha256']==boards['model_sha256']
 assert check['passed'] and check['tests']==9 and repeat['passed'] and optical['passed'] and load(BASE/'baseline-red.json')['baseline_rejected']
 assert not browser['render_errors'] and browser['orbit'] and browser['zoom'];assert {x['mode'] for x in browser['results']}=={'close','crash'}
 for x in browser['results']:assert x['sha256']==digest and x['viewer_loaded'] and x['listener_closed'] and x['launcher_exit']==0
 assert session['exit_reason']=='browser-exited';profile=str(session['profile']).lower();assert not any(profile in ' '.join(p.info['cmdline'] or []).lower() for p in psutil.process_iter(['cmdline']))
 with socket.socket() as s:assert s.connect_ex(('127.0.0.1',session['port']))!=0
 parent=load(ROOT/'output/soviet-grocery-store/v16-grilles/delivery-receipt.json');assert parent['sha256']==meta['baseline_sha256']==sha(ROOT/parent['model'])
 inherited=parent['recipe']+parent['inherited_recipe']
 for r in inherited:assert sha(ROOT/r['path'])==sha(ROOT/r['snapshot'])==r['sha256'],r['path']
 renderer=ROOT/'ferramentas/soviet_grocery_store/v17/render.py';frozen=BASE/'trial-a-source/render.py'
 assert renderer.read_text().replace('candidate-c/soviet_grocery_store_v17.glb','candidate-a/soviet_grocery_store_v17.glb').replace("BASE/'renders-after-c'","BASE/'renders-after-a'")==frozen.read_text()
 before=load(BASE/'renders-before-a/render-manifest.json');after=load(BASE/'renders-after-c/render-manifest.json')
 for manifest,expected,source,folder in [(before,meta['baseline_sha256'],frozen,BASE/'renders-before-a'),(after,digest,renderer,BASE/'renders-after-c')]:
  assert manifest['sha256']==expected and manifest['renderer_sha256']==sha(source)
  assert len(manifest['images'])==5
  for x in manifest['images']:assert sha(folder/x['image'])==x['image_sha256']
 for a,b in zip(before['images'],after['images']):
  for k in ('image','camera','target','lens','shift'):assert a[k]==b[k]
 for b in boards['boards']:
  assert sha(ROOT/b['board'])==b['sha256']
  for x in b['inputs']:assert sha(ROOT/x['path'])==x['sha256']
 for r in meta['new_maps']:
  p=ROOT/r['path'];assert sha(p)==r['sha256']
  with Image.open(p) as im:im.load();assert im.mode=='RGB' and im.size==(2048,1024)
 protected=dict(parent['protected_sha256']);protected[parent['model']]=parent['sha256']
 for p,h in protected.items():assert sha(ROOT/p)==h,p
 evidence=[];decoded=[]
 for folder in [BASE/'renders-before-a',BASE/'renders-after-c',BASE/'review',BASE/'boards']:
  for p in sorted(folder.iterdir()):
   if p.is_file() and p.suffix in ('.json','.png','.jpg','.html'):
    evidence.append({'path':rel(p),'sha256':sha(p)})
    if p.suffix in ('.png','.jpg'):
     with Image.open(p) as im:im.load();decoded.append({'path':rel(p),'sha256':sha(p),'dimensions':list(im.size)})
 for name in ('preservation-c.json','repeatability-c.json','baseline-red.json','optical-pixel-checks.json','selection-preflight.json'):
  p=BASE/name;evidence.append({'path':rel(p),'sha256':sha(p)})
 sources=sorted(p for p in (ROOT/'ferramentas/soviet_grocery_store/v17').iterdir() if p.is_file() and p.suffix in ('.py','.json','.cjs'));sources+=[ROOT/'Revisar mercearia concreto v17.vbs'];recipe.mkdir();frozen_sources=[]
 for p in sources:
  dest=recipe/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);assert sha(p)==sha(dest);frozen_sources.append({'path':rel(p),'snapshot':rel(dest),'sha256':sha(p)})
 out={'model':rel(MODEL),'sha256':digest,'statistics':check['statistics'],'focused_tests':9,'selected_triangles':meta['selected_triangles'],'new_colour_maps':4,'all_geometry_UV_normal_roughness_preserved':True,'baseline_red':True,'viewer':browser,'actual_native_reimport':{'manifest':rel(BASE/'renders-after-c/render-manifest.json'),'mesh_objects':98,'views':5},'presentation':'Fixed same-camera/light A/B. Before captured with exact archived trial-a adapter; current adapter differs only in unused defaults. Canopy lens corrected before final pair; initial clipped set retained separately. Entrance detail clips lower step edge, so whole stair inspection uses dedicated steps-close and overview. Browser light remains its historical separate presentation.','visual_assessment':'Five current native views, three final boards and browser finish-front/base inspected. A too faint/cloudy; B broad blurry patches; C uses narrower nonperiodic edge-attached trails. Limited artistic colour refinement, not physical damage or equality to photo.','remaining':['Reference canopy is still more broken/coarse; this pass adds no geometry relief.','Ordinary offline front glass still appears dark, separate open presentation issue.','Other facade/corner/global likeness gaps remain outside this pass.'],'human_visual_acceptance':'pending','native_Godot_integration':'not_authorized','canonical_asset_replaced':False,'general_regression':{'status':'running','execution_record':rel(BASE/'general-regression-execution.json'),'log':rel(BASE/'general-regression.log'),'scope':'Project regression is not GLB native import/visual acceptance.'},'recipe':frozen_sources,'inherited_recipe':inherited,'evidence':evidence,'decoded_evidence_images':decoded,'protected_sha256':protected}
 receipt.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'model_sha256':digest,'focused_tests':9,'decoded_images':len(decoded),'owned_listener_closed':True,'receipt':rel(receipt)},ensure_ascii=False))
if __name__=='__main__':main()
