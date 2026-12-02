"""Bind final grille candidate, immutable evidence and reused dependency recipe."""
from pathlib import Path
import hashlib,json,shutil,socket
from PIL import Image
import psutil
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v16-grilles';MODEL=BASE/'candidate-c/soviet_grocery_store_v16.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 receipt=BASE/'delivery-receipt.json';recipe=BASE/'recipe'
 if receipt.exists() or recipe.exists():raise FileExistsError('Final immutable destinations already exist')
 modelsha=sha(MODEL);meta=load(MODEL.with_suffix('.asset.json'));check=load(BASE/'preservation-c.json');repeat=load(BASE/'repeatability-c.json');browser=load(BASE/'review/browser-validation.json');optical=load(BASE/'optical-pixel-checks.json');session=load(BASE/'review/review-session.json');boards=load(BASE/'boards/board-manifest.json')
 assert meta['sha256']==check['sha256']==repeat['sha256']==repeat['rebuilt_sha256']==boards['model_sha256']==session['sha256']==modelsha
 assert check['passed'] and check['tests']==8 and repeat['passed'] and optical['passed'];assert load(BASE/'baseline-red.json')['baseline_rejected']
 assert not browser['render_errors'] and browser['orbit'] and browser['zoom'];assert {r['mode'] for r in browser['results']}=={'close','crash'}
 for r in browser['results']:assert r['sha256']==modelsha and r['listener_closed'] and r['viewer_loaded'] and r['launcher_exit']==0
 assert session['exit_reason']=='browser-exited';assert not any(str(session['profile']).lower() in ' '.join(p.info['cmdline'] or []).lower() for p in psutil.process_iter(['cmdline']))
 with socket.socket() as s:assert s.connect_ex(('127.0.0.1',session['port']))!=0
 dependencies=load(ROOT/'output/soviet-grocery-store/v15-storefront/delivery-receipt.json')['recipe']
 for r in dependencies:assert sha(ROOT/r['path'])==sha(ROOT/r['snapshot'])==r['sha256'],r['path']
 renderer=ROOT/'ferramentas/soviet_grocery_store/v16/render.py';frozen=BASE/'trial-b-source/render.py';assert renderer.read_text().replace('candidate-c/soviet_grocery_store_v16.glb','candidate-b/soviet_grocery_store_v16.glb').replace("BASE/'renders-after-c'","BASE/'renders-after-b'")==frozen.read_text()
 evidence=[];decoded=[]
 for folder,expected,source in [(BASE/'renders-before-b',meta['baseline_sha256'],frozen),(BASE/'renders-after-c',modelsha,renderer)]:
  manifest=load(folder/'render-manifest.json');assert manifest['sha256']==expected and manifest['renderer_sha256']==sha(source)
  for im in manifest['images']:assert sha(folder/im['image'])==im['image_sha256']
 for r in boards['boards']:assert sha(ROOT/r['board'])==r['sha256']
 for r in boards['boards']:
  for x in r['inputs']:assert sha(ROOT/x['path'])==x['sha256']
 for folder in [BASE/'renders-before-b',BASE/'renders-after-c',BASE/'review',BASE/'boards']:
  for p in sorted(folder.iterdir()):
   if p.is_file() and p.suffix in ('.json','.png','.jpg','.html'):
    evidence.append({'path':rel(p),'sha256':sha(p)})
    if p.suffix in ('.png','.jpg'):
     with Image.open(p) as im:im.load();decoded.append({'path':rel(p),'sha256':sha(p),'dimensions':list(im.size)})
 sources=sorted(p for p in (ROOT/'ferramentas/soviet_grocery_store/v16').iterdir() if p.is_file() and p.suffix in ('.py','.json','.cjs'));sources+=[ROOT/'Revisar mercearia grades v16.vbs'];frozen_sources=[]
 recipe.mkdir()
 for p in sources:
  dest=recipe/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);assert sha(p)==sha(dest);frozen_sources.append({'path':rel(p),'snapshot':rel(dest),'sha256':sha(p)})
 for name in ('preservation-c.json','repeatability-c.json','baseline-red.json','optical-pixel-checks.json'):
  p=BASE/name;evidence.append({'path':rel(p),'sha256':sha(p)})
 protected=load(ROOT/'output/soviet-grocery-store/v15-storefront/delivery-receipt.json')['protected_sha256']
 for p,h in protected.items():assert sha(ROOT/p)==h,p
 out={'model':rel(MODEL),'sha256':modelsha,'statistics':check['statistics'],'focused_tests':8,'baseline_red':True,'removed_wire_triangles':12000,'added_wire_triangles':12000,'rod_segments':600,'artistic_wire_radius':.0055,'actual_native_reimport':{'manifest':rel(BASE/'renders-after-c/render-manifest.json'),'mesh_objects':98,'images':5},'preservation':'Original document and buffer prefix exact after normalizing only three appended primitives, original wire index replacement, appended accessors/views and buffer length. All other active corners/materials/resources exact.','visual_assessment':'Current five native views, both delivered boards and actual browser storefront inspected. Finer wires with nonperiodic bends replace repeated old sine. Intentional local approximation, not measured reconstruction or engineering claim.','presentation':'Before capture reused with its exact archived adapter; normalized current adapter differs only in default model/output paths, verified. Same camera/light equations. Browser keeps existing viewer lighting, not offline sky.','human_visual_acceptance':'pending','native_Godot_integration':'not_authorized','canonical_asset_replaced':False,'general_regression':{'status':'running','process_id':'proc_1cceaf1f7f18','log':rel(BASE/'general-regression.log'),'scope':'Project regression, not native GLB import proof.'},'remaining':['Ordinary offline front glass still reads dark; optical controls are not visual closure.','Concrete, other facade details and overall resemblance remain outside this local pass.'],'viewer':browser,'recipe':frozen_sources,'inherited_recipe':dependencies,'evidence':evidence,'decoded_evidence_images':decoded,'protected_sha256':protected}
 receipt.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'receipt':rel(receipt),'sha256':modelsha,'focused_tests':8,'decoded_images':len(decoded),'owned_listener_closed':True},ensure_ascii=False))
if __name__=='__main__':main()
