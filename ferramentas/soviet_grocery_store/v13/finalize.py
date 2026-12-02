"""Bind the final exterior-only refinement, exact inside and actual previews."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,socket,sys
import numpy as np
import PIL
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 dest=BASE/'delivery-receipt.json'
 if dest.exists():raise FileExistsError(dest)
 model=BASE/'candidate-b/soviet_grocery_store_v13.glb';h=sha(model);meta=read(model.with_suffix('.asset.json'));qa=read(BASE/'preservation-b.json');repeat=read(BASE/'repeatability-b.json');browser=read(BASE/'review-b/browser-validation.json');pixels=read(BASE/'optical-pixel-checks-b.json');board=read(BASE/'boards-b/board-manifest.json');before=read(BASE/'renders-before-b-focus/render-manifest.json');after=read(BASE/'renders-after-b-focus/render-manifest.json');native=read(BASE/'renders-after-b-focus/native-material-probe.json');state=read(BASE/'review-b/review-session.json')
 assert h==meta['sha256']==qa['sha256']==repeat['candidate_sha256']==repeat['rebuilt_sha256']==after['sha256']==board['model_sha256']==state['sha256']
 assert qa['passed'] and qa['tests']==11 and repeat['passed'] and sum(meta['selected_triangles'].values())==2652
 assert qa['statistics']=={'meshes':71,'primitives':97,'triangles':35282,'degenerate_triangles':0,'images':23}
 assert before['sha256']==board['before_sha256']==meta['baseline_sha256']=='8bed7ced3767fd22004318d6d37ad4edc07540f81d28b44c44aeb88d8ed1daf3'
 paired={'exterior-context.png','base-close.png'};a={x['image']:x for x in before['images']};b={x['image']:x for x in after['images']}
 assert set(a)==paired and set(b)==paired|{'front-finish.png','side-finish.png','roof-finish.png','rear-finish.png'}
 assert before['renderer_sha256']==after['renderer_sha256']==sha(HERE/'render.py')
 for name in paired:
  for field in ('camera','target','lens','shift','projected_model_aabb'):assert a[name][field]==b[name][field]
 assert len(native['exterior'])==8 and all(x['uv_index']==1 and x['colour_space']=='sRGB' for x in native['exterior'])
 assert len(native['inside'])==4 and all(x['material']=='Textured weathered mineral plaster' for x in native['inside'])
 assert pixels['passed'] and len(pixels['controls'])==5
 assert browser['glass_sheets']==10 and browser['optical_import_checked'] and browser['temporary_control_removed'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert {x['mode'] for x in browser['results']}=={'close','crash'} and all(x['sha256']==h and x['listener_closed'] and x['launcher_exit']==0 for x in browser['results'])
 views=read(BASE/'review-b/window-class-views.json');assert {x['view'] for x in views}=={'display-outside','display-inside','side-outside','side-inside','interior-room','interior-back','finish-front','finish-base'}
 spec=importlib.util.spec_from_file_location('closed_profile_observer',HERE.parent/'v12/finalize.py');closed=importlib.util.module_from_spec(spec);spec.loader.exec_module(closed)
 for directory in ('review-a','review-b'):
  s=read(BASE/directory/'review-session.json');assert s['closed_at'];closed.assert_profile_closed(s)
 sock=socket.socket();sock.settimeout(1);assert sock.connect_ex(('127.0.0.1',state['port']))!=0;sock.close()
 images=set()
 for directory,report in (('renders-before-b-focus',before),('renders-after-b-focus',after)):
  for item in report['images']:
   p=BASE/directory/item['image'];assert sha(p)==item['image_sha256'];images.add(p)
 for item in board['boards']:
  p=ROOT/item['board'];assert sha(p)==item['sha256'];images.add(p)
  for source in item['inputs']:assert sha(ROOT/source['path'])==source['sha256']
 for name in ('display-outside','display-inside','side-outside','side-inside','glass-outside','glass-inside','interior-room','interior-back','finish-front','finish-base','browser-front','browser-roof','browser-rear','browser-hero'):images.add(BASE/'review-b'/(name+'.png'))
 for control in pixels['controls']:
  stem='qa-transmission' if control['id']=='entry' else 'qa-'+control['id']
  for mode in ('on','off'):
   p=BASE/'review-b'/(stem+'-'+mode+'.png');assert sha(p)==control[mode+'_sha256'];images.add(p)
 for item in meta['new_maps']:
  p=ROOT/item['image'];assert sha(p)==item['sha256'];images.add(p)
 for p in images:
  with Image.open(p) as image:image.load()
 protected={'output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.glb':'8bed7ced3767fd22004318d6d37ad4edc07540f81d28b44c44aeb88d8ed1daf3','output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb':'3b8a168ae5217433b012f579e131f322450a9be37ace6c3cd41208462f78c9e7','assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb':'883007f4fca79a1e383af9584028ba20778ca061c30fdb86fd86495eef2669e8','output/soviet-grocery-store/v13-exterior-finish/candidate-a/soviet_grocery_store_v13.glb':'6f9f5c3b6c313cf40c2f563d8c3087e316da568b0c7bfc105fd911e41fe52e64'}
 for name,value in protected.items():assert sha(ROOT/name)==value
 assert sha(ROOT/'references/soviet-grocery-store/user-reference.png')=='a56e44d5d17f36480d45bd9fb062a3768fb8529b4f11252e2cc78c95de4c0416'
 inherited=read(ROOT/'output/soviet-grocery-store/v12-white-interior/delivery-receipt.json')['source_snapshot'];sources=set(HERE.glob('*.py'))|set(HERE.glob('*.json'))|set(HERE.glob('*.cjs'))|{ROOT/x['path'] for x in inherited}|{ROOT/'Revisar mercearia acabamento externo v13.vbs'}
 recipe=BASE/'recipe-b';recipe.mkdir();source_records=[]
 for p in sorted(sources):
  assert p.name!='ownership.json' and p.suffix in ('.py','.json','.cjs','.js','.html','.vbs')
  q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);source_records.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 evidence=['preservation-b.json','repeatability-b.json','baseline-red.json','optical-pixel-checks-b.json','renders-before-b-focus/render-manifest.json','renders-after-b-focus/render-manifest.json','renders-after-b-focus/native-material-probe.json','review-b/browser-validation.json','review-b/review-session.json','review-b/glass-import-probe.json','review-b/window-class-views.json','boards-b/board-manifest.json']
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'statistics':qa['statistics'],'focused_tests':qa['tests'],'selected_triangles':meta['selected_triangles'],'selected_triangle_total':sum(meta['selected_triangles'].values()),'change':'Dedicated exterior base-colour atlases only, with UV1 on selected outside users. Original geometry, UV0, normals/tangents, roughness/normal images, all old material definitions and images retained exactly; white interior users, glass, sign, pull, grilles/notices preserved.','native_import':native,'comparison_ids':sorted(paired),'viewer_lifecycle':'Real VBS launcher, all views, orbit/zoom, optical import, normal-close and owned-browser crash passed; no matching owned browser profile or current listener remains.','optical_controls':pixels['controls'],'visual_assessment':'Reduced all-over pale confetti; more clustered coating loss at base/entrance, restrained roof-edge and corner aging. Final native views and exact final boards inspected. Roof-finish is a cropped detail; complete roof checked in browser-roof and rear overview. Geometry/layout remain approximate to the reference; wear is authored, not physically simulated.','human_visual_acceptance':'pending','engine_integration':'not_performed_or_authorized','canonical_asset_replaced':False,'trial_a':'All initial GLB/maps/tests/captures/boards and exact source preserved. It was too clean on the upper white walls; final B adds bounded runoff/corner aging without changing unrelated five map keys.','source_snapshot':source_records,'environment':{'python':sys.version,'numpy':np.__version__,'Pillow':PIL.__version__,'native_renderer':'C:/Program Files/Mixar/mixar.exe, reported Blender-derived 4.3.5 in capture log'},'evidence':[{'path':(BASE/x).relative_to(ROOT).as_posix(),'sha256':sha(BASE/x)} for x in evidence],'decoded_evidence_images':len(images),'protected_sha256':protected}
 dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'focused_tests':qa['tests'],'selected_triangles':receipt['selected_triangle_total'],'native_exterior_materials':len(native['exterior']),'decoded_images':len(images),'viewer_closed':True}))
