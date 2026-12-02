"""Correct comparison header only; retain original study boards and receipt."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v19-glass-presentation';OUT=BASE/'boards-final'
if __name__=='__main__':
 if OUT.exists():raise FileExistsError(OUT)
 manifest=json.loads((BASE/'boards/board-manifest.json').read_text());OUT.mkdir();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);items=[]
 for record in manifest['boards']:
  src=ROOT/record['board'];assert hashlib.sha256(src.read_bytes()).hexdigest()==record['sha256']
  with Image.open(src) as im:im.load();im=im.convert('RGB')
  draw=ImageDraw.Draw(im);draw.rectangle((0,48,im.width,85),fill=(244,242,237))
  text='Mesmo modelo/câmera; sombras e intensidade do ambiente variam conforme o rótulo.' if src.name.startswith('sombras') else 'Mesmo modelo/câmera/luzes neste par; apenas vidro visível ou oculto para diagnóstico.'
  draw.text((18,54),text,font=font,fill=(69,73,77));p=OUT/src.name;im.save(p,quality=95,subsampling=0)
  with Image.open(p) as image:image.load()
  items.append({**record,'board':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'supersedes_header_only':record['board'],'header':text})
 (OUT/'board-manifest.json').write_text(json.dumps({'model_sha256':manifest['model_sha256'],'adopted':False,'reason':'Correct inherited generic same-environment header for presentation-only comparisons. Original boards/receipt preserved.','boards':items},ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Two presentation-only captions corrected; no model/renderer/study receipt changed.')
