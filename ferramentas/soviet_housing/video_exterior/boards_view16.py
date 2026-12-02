"""Camera-only comparison boards; no deformation or content replacement."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-16'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
REF=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
FONT=ImageFont.truetype('arial.ttf',20);SMALL=ImageFont.truetype('arial.ttf',17)

def image(path):
    p=Path(path);im=Image.open(p);im.load();assert im.size==(576,1024);return im.convert('RGB')

def panels(entries,footer,name):
    padding=12;header=44;foot=84
    w=sum(im.width for _,im in entries)+padding*(len(entries)+1);h=max(im.height for _,im in entries)+header+foot
    board=Image.new('RGB',(w,h),'#ece9e2');d=ImageDraw.Draw(board);x=padding
    for label,im in entries:
        d.text((x,10),label,font=FONT,fill='#191919');board.paste(im,(x,header));x+=im.width+padding
    y=h-foot+8
    for row in footer:d.text((padding,y),row,font=SMALL,fill='#191919');y+=23
    dest=OUT/name;assert not dest.exists();board.save(dest,quality=95)
    with Image.open(dest) as check:check.load();assert check.size==(w,h)
    return {'path':str(dest),'sha256':sha(dest),'dimensions':[w,h],'reviewed':False}

def main():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    fit=json.loads((OUT/'camera-fit16-constrained.json').read_text());new=json.loads((OUT/'final/manifest.json').read_text());old=json.loads((OUT/'baseline-render15.json').read_text())
    reference=image(REF);receipt={}
    aged=next(r for r in new['records'] if r['variant']=='video_envelhecido')
    previous=next(v for r in old['records'] if r['variant']=='video_envelhecido' for v in r['renders'] if v['view']=='hero_vertical')
    receipt['comparacao-perspectiva16.jpg']=panels([('Vídeo: quadro de referência',reference),('15: câmera anterior',image(previous['path'])),('16: câmera ajustada; mesmo GLB15',image(aged['renders'][0]['path']))],[
        'Modelo, materiais e luz preservados. Só a câmera mudou; sem deformação das imagens.',
        'Ajuste aproximado por cantos manuais: não recupera lente real nem demonstra fidelidade completa.',
        'Entrada não usada no ajuste. Vegetação/contexto ausentes; desgaste e geometria ainda diferentes.'
    ],'comparacao-perspectiva16.jpg')
    region=(155,530,500,860)
    for record in new['records']:
        condition=record['variant'].split('_',1)[1];name='entrada-comparavel16-'+condition+'.jpg'
        a=reference.crop(region).resize((690,660),Image.Resampling.LANCZOS);b=image(record['renders'][0]['path']).crop(region).resize((690,660),Image.Resampling.LANCZOS)
        receipt[name]=panels([('Vídeo: entrada fora do ajuste',a),('16: '+condition+' / GLB15 intacto',b)],['Mesmo recorte de pixels em ambas as imagens, ampliado igualmente; sem deformar o objeto.',
            'Diferenças de marquise, porta, degraus e desgaste permanecem. Vegetação oculta parte do real.',
            'A iluminação não foi ajustada para imitar o vídeo. Aparência e integração continuam pendentes.'],name)
    entries=[]
    manual=fit['manual_pixels'];native=aged['projection']
    for label,key in [('15: projeção da câmera anterior','baseline_native_pixels'),('16: projeção da câmera aproximada','fitted_native_pixels')]:
        im=reference.copy();d=ImageDraw.Draw(im)
        for idx,((x,y),(u,v)) in enumerate(zip(manual,native[key])):
            color='#ff9d32' if idx<12 else '#35ef8d'
            d.line((x,y,u,v),fill=color,width=2);d.ellipse((x-3,y-3,x+3,y+3),outline='#00e4ff',width=2);d.rectangle((u-3,v-3,u+3,v+3),outline=color,width=2)
        entries.append((label,im))
    receipt['diagnostico-cantos16.jpg']=panels(entries,['Círculos ciano: cantos manuais. Quadrados: projeção nativa dos mesmos pontos do modelo.',
        'Laranja:12cantos centrais usados no ajuste; verde:8laterais fora da otimização (não independentes).',
        'Erros em pixels medem alinhamento desses pontos, não qualidade de material ou igualdade ao vídeo.'],'diagnostico-cantos16.jpg')
    sources={str(Path(__file__).relative_to(ROOT)).replace('\\','/'):sha(__file__),str(REF.relative_to(ROOT)).replace('\\','/'):sha(REF)}
    inputs=[OUT/'camera-fit16-constrained.json',OUT/'final/manifest.json',OUT/'baseline-render15.json',Path(previous['path'])]+[Path(v['path']) for r in new['records'] for v in r['renders']]
    sources.update({str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in inputs})
    p=OUT/'boards16.json';assert not p.exists();p.write_text(json.dumps({'boards':receipt,'input_hashes':sources,'note':'Pixel inspection tracked separately in final receipt; creation is not aesthetic approval.'},indent=2),encoding='utf-8')
    print('BOARDS16_OK',len(receipt))
if __name__=='__main__':main()
