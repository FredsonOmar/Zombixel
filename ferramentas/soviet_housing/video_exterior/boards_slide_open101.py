"""Inspect the actual open window from both sides, inline delivery."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101/open-inspection'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
for label,manifest,view in [('Por fora — janela aberta',OUT/'captures-isolated-fit/manifest.json','outside_isolated'),('Por dentro — vista do verso',OUT/'captures/manifest.json','inside')]:
    m=json.loads(manifest.read_text());assert sha(m['model'])==m['model_sha256'];row=next(x for x in m['renders'] if x['view']==view);assert sha(row['path'])==row['sha256'];rows.append({'label':label,'source':row['path'],'sha256':row['sha256'],'manifest':str(manifest),'manifest_sha256':sha(manifest)})
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
board=Image.new('RGB',(1200,626),(244,243,239));draw=ImageDraw.Draw(board)
for i,row in enumerate(rows):
    draw.text((18+600*i,14),row['label'],font=font,fill=(29,34,37))
    with Image.open(row['source']) as im:im.load();assert im.size==(1200,1000);preview=im.convert('RGB').resize((576,480),Image.Resampling.LANCZOS)
    board.paste(preview,(12+600*i,55))
draw.text((18,550),'A mesma folha deslizada lateralmente; a abertura aparece do lado oposto vista por dentro.',font=small,fill=(40,44,48))
draw.text((18,578),'Conjunto isolado para enxergar o vão. Paredes, cortinas e fundo ocultos só nestes renders.',font=small,fill=(40,44,48))
draw.text((18,602),'Sem cômodo inventado ou animação; modelo fechado original preservado.',font=small,fill=(40,44,48))
p=OUT/'janela-aberta-fora-dentro.jpg';assert not p.exists();board.save(p,quality=94,subsampling=0)
html=OUT/'mostrar-janela-aberta.html';assert not html.exists();encoded=base64.b64encode(p.read_bytes()).decode('ascii');html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style><img alt="Janela aberta vista por fora e pelo lado interno" src="data:image/jpeg;base64,'+encoded+'"></html>',encoding='utf-8')
receipt=OUT/'board.json';assert not receipt.exists();receipt.write_text(json.dumps({'board':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows,'inline_preview':str(html),'inline_preview_sha256':sha(html),'purpose':'Realexportedmodelrenders, isolatedwindowgeometry; notroomorengineering/mechanismdrawing. Nopixelrepaintingoraspectchange.'},indent=2,ensure_ascii=False),encoding='utf-8');print('OPEN101_BOARD_OK',p,html)
