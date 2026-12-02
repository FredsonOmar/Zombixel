"""Six render-derived pixel-art treatments of the revised original AK asset.

Read actual transparent Chromium captures; never synthesize substitute geometry.
Each treatment records palette, sampling, outline and dithering separately.
"""
from pathlib import Path
import base64
import hashlib
import json
import math

from PIL import Image, ImageDraw, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/ak47-authorial-v2'
PREVIEW=ROOT/'docs/main/previews'
BAYER=((0,8,2,10),(12,4,14,6),(3,11,1,9),(15,7,13,5))
PALETTES={
    'console':['#141c27','#25303a','#394650','#53636b','#73858a','#a3b3b4',
               '#27191a','#40231d','#5c3222','#79452c','#9d6543','#bc8759',
               '#d7af77','#ede1c0','#333535','#57564e','#7d7866','#a09a82',
               '#211f25','#3b3b47','#616371','#909299','#c8c9c2','#f5f1db'],
    'outlined':['#171b23','#2d3541','#465465','#697782','#94a3a8',
                '#311c1b','#512c20','#77432b','#9e6540','#c58b55',
                '#e6b87b','#f1deac','#272a2a','#4a4d47','#787b64',
                '#aaad8b','#3a3043','#685568','#9d8590','#e5d6c5'],
    'dither':['#19212b','#303b46','#4a5863','#70818a','#a0afb3',
              '#2c1b1a','#4c2b20','#70402b','#99603e','#bd8859',
              '#dfba81','#f0dfb6','#292d2c','#4d504a','#82856f','#b4b39a'],
    'handheld':['#262c29','#42483b','#60664c','#8d9271','#c0c29a',
                '#3f3029','#634c33','#947348','#bc9c67','#e4d4a2'],
    'noir':['#19232b','#56616a','#a0a6a3','#e8e6d4'],
}
STYLES=[
    {'id':'clean','name':'1 · Pixel limpo','resolution':192,'palette_limit':None,'dither':0,'outline':False,
     'description':'Sombreamento do 3D preservado; pixels finos, sem contorno adicional.'},
    {'id':'console','name':'2 · Console 16-bit','resolution':144,'palette_limit':24,'dither':0,'outline':False,
     'description':'24 cores, sombras agrupadas e transições limpas, sem pontilhado.'},
    {'id':'outlined','name':'3 · Contorno marcado','resolution':128,'palette_limit':20,'dither':0,'outline':True,
     'description':'20 cores, contraste mais forte e contorno externo de um pixel.'},
    {'id':'dither','name':'4 · Retro com dithering','resolution':144,'palette_limit':16,'dither':14,'outline':False,
     'description':'16 cores com pontilhado ordenado nas transições de luz e material.'},
    {'id':'handheld','name':'5 · Portátil terroso','resolution':96,'palette_limit':10,'dither':9,'outline':False,
     'description':'10 cores quentes/oliva, pixels grandes e granulação discreta.'},
    {'id':'noir','name':'6 · Monocromático','resolution':128,'palette_limit':4,'dither':20,'outline':False,
     'description':'Quatro tons claros/escuros, luminância e dithering mais visíveis.'},
]


def rgb(hex_color):
    return tuple(int(hex_color[i:i+2],16) for i in (1,3,5))


def closest(color,palette):
    # Weighted RGB metric preserves dark metal/wood separation.
    return min(palette,key=lambda p:2*(p[0]-color[0])**2+3*(p[1]-color[1])**2+(p[2]-color[2])**2)


def process(image,style):
    image=image.convert('RGBA')
    mask=image.getchannel('A').point(lambda a:255 if a>=128 else 0)
    if style['id']=='clean':
        image.putalpha(mask)
        return image
    palette=[rgb(c) for c in PALETTES[style['id']]]
    result=Image.new('RGBA',image.size)
    src=image.load()
    pixels=result.load()
    for y in range(image.height):
        for x in range(image.width):
            if not mask.getpixel((x,y)):
                continue
            color=src[x,y][:3]
            if style['id']=='noir':
                lum=.2126*color[0]+.7152*color[1]+.0722*color[2]
                # Lift midtones before reducing to four deliberate values.
                lum=255*(max(0,lum)/255)**.78
                color=(lum,lum,lum)
            elif style['id']=='outlined':
                color=tuple(max(0,min(255,(c-82)*1.17+82)) for c in color)
            shift=((BAYER[y%4][x%4]+.5)/16-.5)*style['dither']*2
            color=tuple(max(0,min(255,c+shift)) for c in color)
            pixels[x,y]=(*closest(color,palette),255)
    if style['outline']:
        expanded=mask.filter(ImageFilter.MaxFilter(3))
        edge=Image.new('RGBA',image.size,(*palette[0],255))
        edge.putalpha(expanded)
        edge.alpha_composite(result)
        result=edge
    return result


def data_uri(path):
    return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')


def main():
    model=ROOT/'assets/weapons/ak47_classic.glb'
    model_hash=hashlib.sha256(model.read_bytes()).hexdigest()
    images={}
    records=[]
    tiles=[]
    for style in STYLES:
        record={**style,'views':{}}
        images[style['id']]={}
        for view in ('hero','side','reverse'):
            source=OUT/f'{view}-{style["resolution"]}.png'
            if not source.is_file():
                raise FileNotFoundError(f'Actual model capture missing: {source}')
            with Image.open(source) as image:
                if image.size!=(style['resolution'],style['resolution']):
                    raise ValueError(f'Capture resolution mismatch: {source}')
                rendered=process(image,style)
            destination=OUT/f'{style["id"]}-{view}.png'
            rendered.save(destination,optimize=True)
            record['views'][view]=destination.relative_to(ROOT).as_posix()
            images[style['id']][view]=data_uri(destination)
        records.append(record)
        tiles.append(f'<article data-style="{style["id"]}"><h2>{style["name"]}</h2><div class="tile"><img alt="{style["name"]}" src="{images[style["id"]]["hero"]}"></div><p>{style["description"]}</p><small>{style["resolution"]} × {style["resolution"]} px · '+(f'{style["palette_limit"]} cores' if style['palette_limit'] else 'cores do render')+'</small></article>')
    manifest={'model':'assets/weapons/ak47_classic.glb','model_sha256':model_hash,
              'revision':2,'status':'awaiting_visual_approval','runtime_integrated':False,
              'method':'Actual 3D raster captures; palette/outline/dither treatments, not manual sprite redraws.',
              'geometry_source':'Original project mesh only; deleted external model not used.',
              'reference':'User supplied photo image_d84052.png, silhouette/material reference only.',
              'styles':records,'recipe':'ferramentas/build_ak47_pixel_options.py'}
    (OUT/'pixel-options.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    page='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AK-47 autoral · seis tratamentos pixel art</title><style>
    *{box-sizing:border-box}main{padding:12px;max-width:1040px;color:var(--foreground,#eaf2ff);font-family:inherit}h1{font-size:20px;margin:0 0 7px}.intro{font-size:13px;max-width:78ch;margin:0 0 12px;color:var(--muted-foreground,#aec2d9)}.toolbar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:13px;margin-bottom:16px}select,button{font:inherit;padding:6px 8px;background:var(--card,#102844);color:var(--foreground,#eaf2ff);border:1px solid var(--border,#31506e);border-radius:4px}button{cursor:pointer}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px 16px}article{min-width:0}h2{font-size:15px;margin:0 0 8px}.tile{aspect-ratio:1;display:grid;place-items:center;background:#fff;border:3px solid #111;overflow:hidden;cursor:zoom-in}.tile img{width:100%;height:100%;object-fit:contain;image-rendering:pixelated}article p{font-size:12px;line-height:1.45;margin:7px 0 3px;min-height:36px;color:var(--muted-foreground,#aec2d9)}small{font-size:11px;color:var(--muted-foreground,#aec2d9)}[hidden]{display:none!important}.zoom{position:fixed;inset:0;background:#07182be8;z-index:10;display:grid;place-items:center;padding:12px}.zoom-inner{width:min(650px,100%)}.zoom .tile{width:100%;max-height:74vh;cursor:zoom-out}.zoom header{display:flex;justify-content:space-between;gap:12px;align-items:center;color:#fff;margin-bottom:10px}.zoom img{width:100%;height:100%}@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:420px){.grid{grid-template-columns:1fr}}.footer{font-size:12px;line-height:1.5;color:var(--muted-foreground,#aec2d9);margin:16px 0 0}
    </style></head><body><main><h1>AK-47 autoral · seis opções de pixel art</h1><p class="intro">Mesma arma revisada pela sua foto: coronha inclinada, empunhadura escura, carregador curvo e peças separadas. Todos os estilos abaixo vêm do mesmo modelo 3D autoral.</p><div class="toolbar"><label>Ângulo <select id="angle"><option value="hero">3/4</option><option value="side">Lateral</option><option value="reverse">Lado oposto</option></select></label><span>Clique numa imagem para ampliar.</span></div><section class="grid">'''+''.join(tiles)+'''</section><p class="footer">Estudos de render, sem integração ao gameplay. O seletor troca capturas reais, não gira um modelo ao vivo. O modelo realista externo foi removido; nenhuma malha ou textura dele foi reutilizada. Escolha o tratamento separadamente da aprovação da arma.</p></main><div class="zoom" id="zoom" role="dialog" aria-modal="true" aria-label="Ampliação do tratamento" hidden><div class="zoom-inner"><header><strong id="zoom-title"></strong><button type="button" id="close">Fechar</button></header><div class="tile"><img id="zoom-image" alt="Tratamento ampliado"></div></div></div><script>
    const images=__IMAGES__,angle=document.querySelector('#angle'),zoom=document.querySelector('#zoom');let openStyle=null;
    function update(){document.querySelectorAll('article').forEach(card=>{card.querySelector('img').src=images[card.dataset.style][angle.value]});if(openStyle)document.querySelector('#zoom-image').src=images[openStyle][angle.value];window.__pixelOptionsState={styles:Object.keys(images),angle:angle.value,openStyle}}
    angle.addEventListener('change',update);document.querySelectorAll('article .tile').forEach(tile=>tile.addEventListener('click',()=>{const card=tile.closest('article');openStyle=card.dataset.style;document.querySelector('#zoom-title').textContent=card.querySelector('h2').textContent;zoom.hidden=false;update();document.querySelector('#close').focus()}));function close(){zoom.hidden=true;openStyle=null;update()}document.querySelector('#close').onclick=close;zoom.addEventListener('click',e=>{if(e.target===zoom||e.target.closest('.tile'))close()});addEventListener('keydown',e=>{if(e.key==='Escape')close()});update();
    </script></body></html>'''.replace('__IMAGES__',json.dumps(images,separators=(',',':')))
    encoded=page.encode('utf-8')
    assert len(encoded)<512*1024,len(encoded)
    (PREVIEW/'ak47-pixel-options.html').write_bytes(encoded)
    sheet=Image.new('RGB',(1152,816),'#07182b')
    draw=ImageDraw.Draw(sheet)
    for index,style in enumerate(STYLES):
        x=(index%3)*384
        y=(index//3)*408
        draw.text((x+12,y+8),style['name'],fill='#eaf2ff')
        tile=Image.new('RGBA',(360,360),'white')
        with Image.open(OUT/f'{style["id"]}-hero.png') as image:
            tile.alpha_composite(image.resize((360,360),Image.Resampling.NEAREST))
        sheet.paste(tile.convert('RGB'),(x+12,y+34))
    sheet.save(OUT/'six-options.png')
    print(json.dumps({'styles':len(records),'rendered_options':sum(len(s['views']) for s in records),
                      'gallery':str(PREVIEW/'ak47-pixel-options.html'),'html_bytes':len(encoded),
                      'model_sha256':model_hash},ensure_ascii=False))


if __name__=='__main__':
    main()
