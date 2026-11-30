"""Review26 final comparisons from hash-bound GLBs and fixed cameras."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-26';BASE=OUT/'baseline-review25';NEW=OUT/'final'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FONT=ImageFont.truetype('arial.ttf',20);SMALL=ImageFont.truetype('arial.ttf',17)

def raster(p,h=None):
    if h:assert sha(p)==h
    with Image.open(p) as im:im.load();return im.convert('RGB')
def make(name,panels,footer):
    padding=12;top=44;w=sum(im.width for _,im in panels)+(len(panels)+1)*padding
    measure=ImageDraw.Draw(Image.new('RGB',(1,1)));lines=[]
    for line in footer:
        current=''
        for word in line.split():
            candidate=(current+' '+word).strip()
            if current and measure.textbbox((0,0),candidate,font=SMALL)[2]>w-2*padding:lines.append(current);current=word
            else:current=candidate
        if current:lines.append(current)
    bbox=measure.textbbox((0,0),'Agjpç',font=SMALL);pitch=bbox[3]-min(0,bbox[1])+7
    bottom=16+len(lines)*pitch;h=max(im.height for _,im in panels)+top+bottom
    board=Image.new('RGB',(w,h),'#ece9e2');draw=ImageDraw.Draw(board);x=padding
    for title,im in panels:draw.text((x,9),title,font=FONT,fill='#161616');board.paste(im,(x,top));x+=im.width+padding
    for i,line in enumerate(lines):draw.text((padding,h-bottom+8+i*pitch),line,font=SMALL,fill='#161616')
    dest=OUT/name;assert not dest.exists();board.save(dest,quality=95)
    with Image.open(dest) as im:im.load();assert im.size==(w,h)
    return {'path':str(dest),'sha256':sha(dest),'dimensions':[w,h]}
def main():
    before=json.loads((BASE/'output/soviet-housing-video-exterior/review-25/final/manifest.json').read_text());after=json.loads((NEW/'manifest.json').read_text());oldfit=json.loads((BASE/'output/soviet-housing-video-exterior/review-25/final/manifest-reference25.json').read_text());newfit=json.loads((NEW/'manifest-reference26.json').read_text());receipt={};inputs={}
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png';ref=raster(reference);inputs[str(reference)]=sha(reference)
    for condition in ('conservado','envelhecido'):
        variant='video_'+condition;old=next(r for r in before['records'] if r['variant']==variant);now=next(r for r in after['records'] if r['variant']==variant)
        candidate=OUT/'candidate'/('bloco_baixo_'+variant+'.glb');assert sha(candidate)==now['model_sha256']
        for view in ('entrada','hero_vertical'):
            a=next(v for v in old['renders'] if v['view']==view);b=next(v for v in now['renders'] if v['view']==view);ap=BASE/'output/soviet-housing-video-exterior/review-25/final'/(variant+'_'+view+'.png')
            assert all(a[k]==b[k] for k in ('camera_xyz','target_xyz','lens_mm'))
            left=raster(ap,a['sha256']);right=raster(b['path'],b['sha256']);assert left.size==right.size;inputs[str(ap)]=a['sha256'];inputs[b['path']]=b['sha256']
            name='comparacao26-'+variant+'-'+view+'.jpg';receipt[name]=make(name,[('25: '+condition+' / '+view,left),('26: mesma câmera e iluminação',right)],['Divisor das janelas centrais à esquerda; vãos/câmera/luz preservados25.',
                'Geometria autoral aproximada; não é levantamento métrico nem aprovação estética.'])
        a=next(r for r in oldfit['records'] if r['variant']==variant);b=next(r for r in newfit['records'] if r['variant']==variant)
        selfields=('camera_xyz','camera_right','camera_up','lens_mm','sensor_fit','sensor_width_mm')
        av=a['renders'][0];bv=b['renders'][0];assert all(av[k]==bv[k] for k in selfields)
        ap=BASE/'output/soviet-housing-video-exterior/review-25/final'/(variant+'_reference_fit.png');left=raster(ap,av['sha256']);right=raster(bv['path'],bv['sha256']);inputs[str(ap)]=av['sha256'];inputs[bv['path']]=bv['sha256']
        # Same reference-coordinate crop; never object warping or independent zoom.
        region=(220,30,327,532);ims=[im.crop(region).resize((214,1004),Image.Resampling.LANCZOS) for im in (ref,left,right)]
        name='janelas-video-antes-depois26-'+condition+'.jpg';receipt[name]=make(name,list(zip(('Vídeo: janelas','Antes25: câmera16','Depois26: câmera16'),ims)),['Mesmo recorte e ampliação2x; câmera16 aproximada, não calibrada.',
            'Modelo ainda diferente em geometria, pátina, reflexos e contexto; versão '+condition+'.',
            'Quatro divisores e oito vidros ajustados; materiais e31imagens preservados25.'])
    latest=next(r for r in newfit['records'] if r['variant']=='video_envelhecido')['renders'][0];name='referencia-modelo-final26.jpg';receipt[name]=make(name,[('Vídeo: quadro03',ref),('26: vista aproximada16 fixa',raster(latest['path'],latest['sha256']))],['Partição assimétrica das janelas centrais. Materiais/iluminação preservados25.',
        'Câmera aproximada; aparência pendente de aprovação e objetivo de igualdade incompleto.'])
    for p in (NEW/'manifest.json',NEW/'manifest-reference26.json',Path(__file__)):inputs[str(p)]=sha(p)
    target=OUT/'boards26.json';assert not target.exists();target.write_text(json.dumps({'boards':receipt,'input_hashes':inputs},indent=2),encoding='utf-8');print('BOARDS26_OK',len(receipt))
if __name__=='__main__':main()
