"""102 inspected closed-front and open two-sided images, equal leaf widths."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/equal-window102'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=json.loads((OUT/'captures/manifest.json').read_text());assert {v['view'] for v in m['renders']}=={'closed_front','outside_isolated','inside'}
board=Image.new('RGB',(1200,450),(244,243,239));d=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);rows=[]
for i,(view,label) in enumerate((('closed_front','Fechada — folhas iguais'),('outside_isolated','Aberta — por fora'),('inside','Aberta — por dentro'))):
    row=next(x for x in m['renders'] if x['view']==view);assert sha(row['path'])==row['sha256'] and sha(row['model'])==row['model_sha256']
    with Image.open(row['path']) as im:im.load();assert im.size==(1200,1000);im=im.convert('RGB').resize((384,320),Image.Resampling.LANCZOS)
    x=8+400*i;d.text((x,12),label,font=font,fill=(26,31,34));board.paste(im,(x,48));rows.append({'label':label,**row})
d.text((15,385),'Caixilhos e vidros com larguras iguais. O vão externo e a diferença de profundidade foram mantidos.',font=small,fill=(45,49,51))
d.text((15,412),'Na posição aberta, uma folha fica parcialmente escondida atrás da outra. Conjunto isolado; sem cômodo.',font=small,fill=(45,49,51))
p=OUT/'folhas-iguais102.jpg';assert not p.exists();board.save(p,quality=95,subsampling=0)
html=OUT/'mostrar-folhas-iguais102.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style><img alt="Folhas iguais: fechada de frente, aberta por fora e por dentro" src="data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode('ascii')+'"></html>',encoding='utf-8')
receipt=OUT/'board102.json';assert not receipt.exists();receipt.write_text(json.dumps({'board':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows,'inline_preview':str(html),'inline_preview_sha256':sha(html),'source_manifest':str(OUT/'captures/manifest.json'),'source_manifest_sha256':sha(OUT/'captures/manifest.json'),'scope':'Currentactualexportedclosed/openGLBrenders, samewidthnotmereperspective; closedfrontorthographicandopenperspective. Reusedexistinginspectionlighting, walls/backinghiddenonlyinrender. No roomorfunctionalmechanism.'},indent=2,ensure_ascii=False),encoding='utf-8');print('EQUAL102_BOARD',p,html)
