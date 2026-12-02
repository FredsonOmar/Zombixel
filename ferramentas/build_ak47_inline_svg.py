"""Script-free inline preview made from the exact six existing pixel renders.

Embed pixel runs as SVG rectangles: no external resources, no data-URL images,
no JavaScript, no dependency on a file:// iframe or a live preview server.
"""
from pathlib import Path
import html
import json

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/ak47-authorial-v2'


def pixel_svg(path,label):
    with Image.open(path).convert('RGBA') as image:
        w,h=image.size
        pixels=image.load()
        runs=[]
        opaque=0
        for y in range(h):
            x=0
            while x<w:
                color=pixels[x,y]
                if not color[3]:
                    x+=1
                    continue
                start=x
                while x<w and pixels[x,y]==color:
                    x+=1
                opaque+=x-start
                runs.append(f'<rect x="{start}" y="{y}" width="{x-start}" height="1" fill="#{color[0]:02x}{color[1]:02x}{color[2]:02x}"/>')
        assert opaque==sum(1 for p in image.get_flattened_data() if p[3])
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}" shape-rendering="crispEdges">'+''.join(runs)+'</svg>',opaque,len(runs)


def main():
    manifest=json.loads((OUT/'pixel-options.json').read_text(encoding='utf-8'))
    cards=[]
    proof=[]
    for style in manifest['styles']:
        label=style['name']
        svg,count,runs=pixel_svg(ROOT/style['views']['hero'],label)
        cards.append('<section class="asset"><h2>'+html.escape(label)+'</h2><div class="tile">'+svg+'</div><p>'+html.escape(style['description'])+'</p></section>')
        proof.append({'id':style['id'],'source':style['views']['hero'],'opaque_pixels':count,'svg_runs':runs})
    page='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AK-47 · seis estilos</title><style>
    *{box-sizing:border-box}.ak-preview{width:600px;max-width:100%;color:var(--foreground,#28313c);font-family:inherit;padding:4px 0 10px}.ak-preview h1{font-size:19px;line-height:1.3;margin:0 0 6px}.ak-preview .intro{font-size:12px;line-height:1.4;color:var(--muted-foreground,#596474);margin:0 0 12px}.ak-preview .cards{display:flex;flex-wrap:wrap;gap:14px 12px}.ak-preview .asset{width:calc(50% - 6px);min-width:0}.ak-preview h2{font-size:13px;line-height:1.35;margin:0 0 5px}.ak-preview .tile{width:100%;aspect-ratio:1;background:#fff;border:2px solid #111;overflow:hidden}.ak-preview svg{display:block;width:100%;height:100%}.ak-preview p{font-size:11px;line-height:1.35;color:var(--muted-foreground,#596474);margin:5px 0 0}.ak-preview .footer{margin-top:10px}
    </style></head><body><div class="ak-preview"><h1>AK-47 autoral · seis opções pixel art</h1><p class="intro">Mesma arma, seis tratamentos. Imagens reais da revisão feita pela sua referência.</p><div class="cards">'''+''.join(cards)+'''</div><p class="footer">Comparação de renders, sem integração ao jogo. Opções 2 e 3: paleta limpa ou contorno mais marcado.</p></div></body></html>'''
    encoded=page.encode('utf-8')
    assert len(encoded)<512*1024,len(encoded)
    target=ROOT/'docs/main/previews/ak47-preview-chat.html'
    target.write_bytes(encoded)
    report={'source_model_sha256':manifest['model_sha256'],'styles':proof,'html_bytes':len(encoded),'scripts':0,'external_resources':0,'data_url_images':0,'pixel_runs_exact':True}
    (OUT/'inline-svg-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'file':str(target),'styles':len(proof),'bytes':len(encoded),'scripts':0,'external_resources':0}))


if __name__=='__main__':
    main()
