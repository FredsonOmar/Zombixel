"""Publish a verified comparison and receipt; no canonical source replacement."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,socket
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
if __name__=='__main__':
 out=BASE/'delivery-receipt.json'
 if out.exists():raise FileExistsError(out)
 model=BASE/'candidate/soviet_grocery_store_v14.glb';h=sha(model);qa=read(BASE/'preservation.json');repeat=read(BASE/'repeatability.json');browser=read(BASE/'review/browser-validation.json');before=read(BASE/'renders-before/render-manifest.json');after=read(BASE/'renders-after/render-manifest.json');assert h==qa['sha256']==repeat['sha256']==repeat['rebuilt_sha256']==after['sha256'];assert qa['passed'] and qa['tests']==5 and repeat['passed'];assert browser['glass_sheets']==10 and not browser['render_errors'] and all(r['sha256']==h and r['listener_closed'] and r['launcher_exit']==0 for r in browser['results'])
 assert {x['image'] for x in before['images']}=={x['image'] for x in after['images']}=={'side-accessories.png','exterior-context.png'}
 for old,new in zip(before['images'],after['images']):
  assert old['image']==new['image']
  for field in ('camera','target','lens','shift'):assert old[field]==new[field]
 for directory,manifest in (('renders-before',before),('renders-after',after)):
  for item in manifest['images']:
   p=BASE/directory/item['image'];assert sha(p)==item['image_sha256']
   with Image.open(p) as im:im.load()
 spec=importlib.util.spec_from_file_location('profile_observer',HERE.parent/'v12/finalize.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 for directory in ('review','review-first-closed-tab','review-endpoint-busy'):
  state=read(BASE/directory/'review-session.json');assert state['closed_at'];v.assert_profile_closed(state);s=socket.socket();s.settimeout(1);assert s.connect_ex(('127.0.0.1',state['port']))!=0;s.close()
 font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21);board=Image.new('RGB',(1548,650),(244,242,237));d=ImageDraw.Draw(board);d.text((18,12),'Mercearia — sem tubo/fiação e luminária lateral',font=font,fill=(30,34,37));inputs=[]
 for i,(directory,label) in enumerate((('renders-before','Antes — v13'),('renders-after','Depois — v14'))):
  p=BASE/directory/'side-accessories.png'
  with Image.open(p) as im:im.load();im=im.convert('RGB').resize((750,518),Image.Resampling.LANCZOS)
  x=18+i*762;d.text((x,57),label,font=small,fill=(30,34,37));board.paste(im,(x,92));inputs.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
 d.text((18,618),'Somente o conjunto indicado foi retirado. Mesma câmera e iluminação.',font=small,fill=(65,69,72));path=BASE/'sem-tubo-e-luminaria.jpg';board.save(path,quality=95,subsampling=0)
 with Image.open(path) as im:im.load()
 recipe=BASE/'recipe';recipe.mkdir();sources=list(HERE.glob('*.py'))+list(HERE.glob('*.cjs'))+[ROOT/'Revisar mercearia sem tubo e luminaria v14.vbs',ROOT/'ferramentas/soviet_housing/validate.py',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py'];source_records=[]
 for p in sources:
  q=recipe/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);source_records.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'snapshot':q.relative_to(ROOT).as_posix()})
 receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':h,'focused_tests':5,'removed_triangles':456,'scope':'Remove three conduit segments, side lamp diffuser, plate and two cage bars only. Yellow alarm and window fluorescent strips retained. Exact subtraction; no repainted wall or regenerated textures.','preservation':'All old BIN bytes, materials/images, nodes and geometry accessors unchanged. Two index bindings reference retained triangles only. No new geometry. Interior white/glass/sign/exterior finish and all unrelated oriented corners exact.','board':path.relative_to(ROOT).as_posix(),'board_sha256':sha(path),'inputs':inputs,'source_snapshot':source_records,'viewer':'Real launcher close/crash, orbit/zoom and all existing views/optical probes passed; owned profiles/listeners closed. Earlier closed-tab and transient EBUSY endpoint attempts retained; local observer retries transient endpoint read within original deadline.','human_visual_acceptance':'pending','engine_integration':'not_performed_or_authorized','canonical_replaced':False,'baseline_sha256':before['sha256']};out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sha256':h,'board':str(path),'tests':5,'closed':True}))
