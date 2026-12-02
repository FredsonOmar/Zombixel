"""Review20 final comparisons from hash-bound GLBs and fixed cameras."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-20';BASE=OUT/'baseline-review19';NEW=OUT/'final'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FONT=ImageFont.truetype('arial.ttf',20);SMALL=ImageFont.truetype('arial.ttf',17)

def raster(p,h=None):
    if h:assert sha(p)==h
    with Image.open(p) as im:im.load();return im.convert('RGB')
def make(name,panels,footer):
    padding=12;top=44;bottom=80;w=sum(im.width for _,im in panels)+(len(panels)+1)*padding;h=max(im.height for _,im in panels)+top+bottom
    board=Image.new('RGB',(w,h),'#ece9e2');draw=ImageDraw.Draw(board);x=padding
    for title,im in panels:draw.text((x,9),title,font=FONT,fill='#161616');board.paste(im,(x,top));x+=im.width+padding
    for i,line in enumerate(footer):draw.text((padding,h-bottom+8+i*22),line,font=SMALL,fill='#161616')
    dest=OUT/name;assert not dest.exists();board.save(dest,quality=95)
    with Image.open(dest) as im:im.load();assert im.size==(w,h)
    return {'path':str(dest),'sha256':sha(dest),'dimensions':[w,h]}
def main():
    before=json.loads((BASE/'output/soviet-housing-video-exterior/review-19/final/manifest.json').read_text());after=json.loads((NEW/'manifest.json').read_text());oldfit=json.loads((BASE/'output/soviet-housing-video-exterior/review-19/final/manifest-reference19.json').read_text());newfit=json.loads((NEW/'manifest-reference20.json').read_text());receipt={};inputs={}
    reference=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png';ref=raster(reference);inputs[str(reference)]=sha(reference)
    for condition in ('conservado','envelhecido'):
        variant='video_'+condition;old=next(r for r in before['records'] if r['variant']==variant);now=next(r for r in after['records'] if r['variant']==variant)
        candidate=OUT/'candidate'/('bloco_baixo_'+variant+'.glb');assert sha(candidate)==now['model_sha256']
        for view in ('entrada','hero_vertical'):
            a=next(v for v in old['renders'] if v['view']==view);b=next(v for v in now['renders'] if v['view']==view);ap=BASE/'output/soviet-housing-video-exterior/review-19/final'/(variant+'_'+view+'.png')
            assert all(a[k]==b[k] for k in ('camera_xyz','target_xyz','lens_mm'))
            left=raster(ap,a['sha256']);right=raster(b['path'],b['sha256']);assert left.size==right.size;inputs[str(ap)]=a['sha256'];inputs[b['path']]=b['sha256']
            name='comparacao20-'+variant+'-'+view+'.jpg';receipt[name]=make(name,[('19: '+condition+' / '+view,left),('20: mesma câmera e iluminação',right)],['Só a distribuição visual do agregado da fachada mudou; geometria e demais materiais preservados.',
                'Geometria autoral aproximada; não é levantamento métrico nem aprovação estética.'])
        a=next(r for r in oldfit['records'] if r['variant']==variant);b=next(r for r in newfit['records'] if r['variant']==variant)
        selfields=('camera_xyz','camera_right','camera_up','lens_mm','sensor_fit','sensor_width_mm')
        av=a['renders'][0];bv=b['renders'][0];assert all(av[k]==bv[k] for k in selfields)
        ap=BASE/'output/soviet-housing-video-exterior/review-19/final'/(variant+'_reference_fit.png');left=raster(ap,av['sha256']);right=raster(bv['path'],bv['sha256']);inputs[str(ap)]=av['sha256'];inputs[bv['path']]=bv['sha256']
        # Same reference-coordinate crop; never object warping or independent zoom.
        region=(155,530,500,860);ims=[im.crop(region).resize((552,528),Image.Resampling.LANCZOS) for im in (ref,left,right)]
        name='entrada-video-antes-depois20-'+condition+'.jpg';receipt[name]=make(name,list(zip(('Vídeo: entrada','Antes19: câmera16','Depois20: câmera16'),ims)),['Mesmo recorte ampliado igualmente; câmera aproximada16 fixa, sem recuperar lente real.',
            'Modelo ainda diferente em geometria, pátina, reflexos e contexto; versão '+condition+'.',
            'Cor e normal do agregado revisados; UVs/paleta/altura artística/rugosidade preservados19.'])
    latest=next(r for r in newfit['records'] if r['variant']=='video_envelhecido')['renders'][0];name='referencia-modelo-final20.jpg';receipt[name]=make(name,[('Vídeo: quadro03',ref),('20: vista aproximada16 fixa',raster(latest['path'],latest['sha256']))],['Agregado mais graúdo na fachada. Câmera/luz fixas; não é scan nem medida do material real.',
        'Câmera aproximada; aparência pendente de aprovação e objetivo de igualdade incompleto.'])
    oldaged=next(r for r in oldfit['records'] if r['variant']=='video_envelhecido')['renders'][0]
    oldpath=BASE/'output/soviet-housing-video-exterior/review-19/final/video_envelhecido_reference_fit.png'
    region=(70,240,230,500);crops=[im.crop(region).resize((480,780),Image.Resampling.LANCZOS) for im in (ref,raster(oldpath,oldaged['sha256']),raster(latest['path'],latest['sha256']))]
    name='detalhe-agregado20.jpg';receipt[name]=make(name,list(zip(('Vídeo: fachada','19: grão anterior','20: agregado mais graúdo'),crops)),['Mesmo recorte de pixels ampliado igualmente; sem distorcer o objeto ou trocar câmera/luz.',
        'Mudança de textura de cor/normal, não geometria. Paleta e amplitude de altura da receita preservadas.',
        'Material real não identificado; pátina, juntas, vidro e iluminação/contexto ainda diferentes.'])
    for p in (NEW/'manifest.json',NEW/'manifest-reference20.json',Path(__file__)):inputs[str(p)]=sha(p)
    target=OUT/'boards20.json';assert not target.exists();target.write_text(json.dumps({'boards':receipt,'input_hashes':inputs},indent=2),encoding='utf-8');print('BOARDS20_OK',len(receipt))
if __name__=='__main__':main()
