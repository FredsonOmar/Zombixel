"""Bind exact final corner repair and its visual/technical evidence, no publication."""
from pathlib import Path
import hashlib,json,shutil,socket
from PIL import Image
import psutil
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v18-corner';MODEL=BASE/'candidate-e/soviet_grocery_store_v18.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 receipt=BASE/'delivery-receipt.json';recipe=BASE/'recipe'
 if receipt.exists() or recipe.exists():raise FileExistsError('Final immutable destination occupied')
 meta=load(MODEL.with_suffix('.asset.json'));check=load(BASE/'preservation-final-e.json');repeat=load(BASE/'repeatability-e.json');browser=load(BASE/'review/browser-validation.json');session=load(BASE/'review/review-session.json');boards=load(BASE/'boards/board-manifest.json');optical=load(BASE/'optical-pixel-checks.json');controls=load(BASE/'observer-controls.json');digest=sha(MODEL)
 assert digest==meta['sha256']==check['sha256']==repeat['sha256']==repeat['rebuilt_sha256']==session['sha256']==boards['model_sha256']
 assert check['passed'] and check['tests']==8 and repeat['passed'] and optical['passed'] and controls['passed'] and load(BASE/'baseline-red.json')['baseline_rejected']
 assert not browser['render_errors'] and browser['orbit'] and browser['zoom'];assert {x['mode'] for x in browser['results']}=={'close','crash'}
 for x in browser['results']:assert x['sha256']==digest and x['viewer_loaded'] and x['listener_closed'] and x['launcher_exit']==0
 assert session['exit_reason']=='browser-exited';profile=str(session['profile']).lower();assert not any(profile in ' '.join(p.info['cmdline'] or []).lower() for p in psutil.process_iter(['cmdline']))
 with socket.socket() as s:assert s.connect_ex(('127.0.0.1',session['port']))!=0
 parent=load(ROOT/'output/soviet-grocery-store/v17-concrete/delivery-receipt.json');assert sha(ROOT/parent['model'])==parent['sha256']==meta['baseline_sha256']
 inherited=parent['recipe']+parent['inherited_recipe']
 for x in inherited:assert sha(ROOT/x['path'])==sha(ROOT/x['snapshot'])==x['sha256'],x['path']
 renderer=ROOT/'ferramentas/soviet_grocery_store/v18/render.py';before_source=BASE/'trial-a-source/render.py'
 assert renderer.read_text().replace('candidate-e/soviet_grocery_store_v18.glb','candidate-a/soviet_grocery_store_v18.glb').replace("BASE/'renders-after-e'","BASE/'renders-after-a'")==before_source.read_text()
 before=load(BASE/'renders-before-a/render-manifest.json');after=load(BASE/'renders-after-e/render-manifest.json')
 for manifest,expected,source,folder in [(before,parent['sha256'],before_source,BASE/'renders-before-a'),(after,digest,renderer,BASE/'renders-after-e')]:
  assert manifest['sha256']==expected and manifest['renderer_sha256']==sha(source) and len(manifest['images'])==5
  for x in manifest['images']:assert sha(folder/x['image'])==x['image_sha256']
 for a,b in zip(before['images'],after['images']):
  for k in ('image','camera','target','lens','shift'):assert a[k]==b[k]
 for b in boards['boards']:
  assert sha(ROOT/b['board'])==b['sha256']
  for x in b['inputs']:assert sha(ROOT/x['path'])==x['sha256']
 protected=dict(parent['protected_sha256']);protected[parent['model']]=parent['sha256']
 for p,h in protected.items():assert sha(ROOT/p)==h,p
 evidence=[];decoded=[]
 for folder in [BASE/'renders-before-a',BASE/'renders-after-e',BASE/'review',BASE/'boards',BASE/'diagnosis-renders']:
  for p in sorted(folder.iterdir()):
   if p.is_file() and p.suffix in ('.json','.png','.jpg','.html'):
    evidence.append({'path':rel(p),'sha256':sha(p)})
    if p.suffix in ('.png','.jpg'):
     with Image.open(p) as im:im.load();decoded.append({'path':rel(p),'sha256':sha(p),'dimensions':list(im.size)})
 for name in ('preservation-final-e.json','repeatability-e.json','baseline-red.json','optical-pixel-checks.json','observer-controls.json','corner-first-hits.json','tangent-diagnosis-b.json','float-frame-diagnosis-c.json'):
  p=BASE/name;evidence.append({'path':rel(p),'sha256':sha(p)})
 sources=sorted(p for p in (ROOT/'ferramentas/soviet_grocery_store/v18').iterdir() if p.is_file() and p.suffix in ('.py','.json','.cjs'));sources+=[ROOT/'Revisar mercearia quina v18.vbs'];recipe.mkdir();snapshots=[]
 for p in sources:
  dest=recipe/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);assert sha(p)==sha(dest);snapshots.append({'path':rel(p),'snapshot':rel(dest),'sha256':sha(p)})
 out={'model':rel(MODEL),'sha256':digest,'statistics':check['statistics'],'focused_tests':8,'selected_source_triangles':142,'selected_output_triangles':111,'materials_images_texture_payloads_preserved':True,'new_materials_or_images':False,'geometric_scope':'Only left corner coincident plaster/red/coping return surfaces. Red outer edge moved to existing side-coating x=-6.515 plane; no new covering strip. Exact unrelated corners/resources, all old binary bytes retained as inactive prefix.','shading_scope':'NORMAL/TANGENT rebuilt only on the selected new corner triangles from actual FLOAT POSITION/UV; old protected buffers remain exact.','effective_existing_face_endpoint_y':{'plaster':-3.392000198364258,'red':-3.4000000953674316,'coping':-3.4780001640319824},'baseline_red':True,'observer_controls':controls,'viewer':browser,'actual_native_reimport':{'manifest':rel(BASE/'renders-after-e/render-manifest.json'),'mesh_objects':98,'views':5},'visual_assessment':'All five final native renders, three final boards and actual browser hero inspected. Black wall and coping stripes removed without the recess exposed by omission-only diagnosis. Slight pre-existing red top-height transition remains, no claim of global seamless reconstruction.','presentation':'Same cameras/light before and after; exact archived before adapter differs from final only in default model/output paths. Browser keeps historical lighting, distinct from offline sky.','historical_trials':'A wall repair left coping stripe; B shading-frame failure; C FLOAT sliver normal mismatch; D UV collapse stopped before model write; E stale count assertion corrected after exact endpoint clipping removed two slivers. Sources/candidates/logs preserved; no tolerance widened.','remaining':['Ordinary offline front glass remains dark; optical flags/tests are not visual closure.','Reference weathering/layout/global resemblance differences remain outside this corner repair.'],'human_visual_acceptance':'pending','native_Godot_integration':'not_authorized','canonical_asset_replaced':False,'general_regression':{'status':'running','execution_record':rel(BASE/'general-regression-execution.json'),'log':rel(BASE/'general-regression.log'),'scope':'Project regression, not native GLB import or appearance proof.'},'recipe':snapshots,'inherited_recipe':inherited,'evidence':evidence,'decoded_evidence_images':decoded,'protected_sha256':protected}
 receipt.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'model_sha256':digest,'focused_tests':8,'decoded_images':len(decoded),'owned_listener_closed':True,'receipt':rel(receipt)},ensure_ascii=False))
if __name__=='__main__':main()
