"""Assemble the inspected same-camera correction board and bind delivery checks."""
from pathlib import Path
import hashlib
import json
import shutil
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v5-no-blue'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
model=BASE/'candidate/soviet_grocery_store_v5.glb'
a=json.loads((BASE/'before/render-manifest.json').read_text())
b=json.loads((BASE/'renders/render-manifest.json').read_text())
r=json.loads((BASE/'preservation.json').read_text())
q=json.loads((BASE/'repeatability.json').read_text())
v=json.loads((BASE/'review/browser-validation.json').read_text())
assert r['passed'] and q['byte_identical']
assert sha(model)==b['sha256']==r['model_sha256']==q['first_sha256']==q['second_sha256']
assert all(x['sha256']==sha(model) and x['listener_closed'] and x['launcher_exit']==0 for x in v['results'])
name='blue-wall-close.png'
av=next(x for x in a['images'] if x['image']==name)
bv=next(x for x in b['images'] if x['image']==name)
for key in ('camera','target','lens','shift'):assert av[key]==bv[key]
for folder,man in [(BASE/'before',a),(BASE/'renders',b)]:
    for item in man['images']:assert sha(folder/item['image'])==item['image_sha256']
board_path=BASE/'sem-rabisco-antes-depois.jpg'
if board_path.exists():raise FileExistsError(board_path)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',27)
canvas=Image.new('RGB',(1440,650),(44,44,41));draw=ImageDraw.Draw(canvas)
for x,folder,title in [(0,'before','ANTES'),(720,'renders','SEM O RABISCO AZUL')]:
    with Image.open(BASE/folder/name) as image:
        image.load();image=image.convert('RGB').resize((720,600),Image.Resampling.LANCZOS)
        canvas.paste(image,(x,50))
    draw.text((x+15,9),title,font=font,fill=(238,234,220))
canvas.save(board_path,quality=95)
recipe=BASE/'recipe';recipe.mkdir(exist_ok=False)
for p in HERE.iterdir():
    if p.is_file():shutil.copy2(p,recipe/p.name)
receipt={'model':model.relative_to(ROOT).as_posix(),'sha256':sha(model),'baseline_sha256':a['sha256'],'tests_passed':r['tests'],'removed_triangles':r['removed_triangles'],'unrelated_meshes_attributes_materials_images_exact':r['unrelated_semantic_meshes_exact'] and r['all_image_bytes_exact'],'rebuild_byte_identical':q['byte_identical'],'before_render':av,'after_render':bv,'comparison_image':board_path.relative_to(ROOT).as_posix(),'comparison_sha256':sha(board_path),'launcher':'Revisar mercearia sem rabisco.vbs','human_visual_acceptance':'pending','engine_integration':False,'gameplay_regression':'No new gameplay/assets-in-runtime change; prior general regression is historical, not a fresh v5 integration test.'}
(BASE/'delivery-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False))
