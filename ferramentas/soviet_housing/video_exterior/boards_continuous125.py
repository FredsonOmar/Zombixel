"""125 continuous height surface comparison, same camera/light as122."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment125';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def make(name,size,items,footers,height):
    im=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(im);column=size[0]//len(items);rows=[]
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=font)[2]<column-22
        with Image.open(path) as src:src.load();src=src.convert('RGB');src=src.crop(crop) if crop else src
        s=min((column-24)/src.width,height/src.height);src=src.resize((round(src.width*s),round(src.height*s)),Image.Resampling.LANCZOS);d.text((12+i*column,15),label,font=font,fill=(28,33,35));im.paste(src,(12+i*column+(column-24-src.width)//2,52+(height-src.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_dimensions':src.size})
    for i,text in enumerate(footers):assert d.textbbox((0,0),text,font=font)[2]<size[0]-36;d.text((18,size[1]-60+29*i),text,font=font,fill=(43,48,50))
    p=OUT/name;assert not p.exists();im.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':size,'inputs':rows}


def main():
    c=json.loads((OUT/'claim.json').read_text());pairs={}
    for view in ('grain','general'):
        m=json.loads((OUT/('capture-'+view)/'after/manifest.json').read_text());old=json.loads(Path(m['control_manifest']).read_text());a,b=m['record']['renders'][0],old['record']['renders'][0]
        for row in (a,b):assert sha(row['path'])==row['sha256']
        assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert sha(m['record']['model'])==m['record']['model_sha256'];pairs[view]=(a,b)
    a,b=pairs['grain'];boards=[make('detalhe-reboco125.jpg',(1200,700),[('Referência — outra luz/perspectiva',Path(c['reference']),(60,100,620,1050)),('123 — fragmentos separados',Path(b['path']),(500,0,1200,900)),('125 — superfície contínua',Path(a['path']),(500,0,1200,900))],['Geometria contínua com o mesmo acabamento fino da parede; câmera e luz mantidas.','Transição menos abrupta, mas agregado ainda mais suave que a referência. Sem aceite final.'],560)]
    a,b=pairs['general'];boards.append(make('contexto-reboco125.jpg',(1200,570),[('123 — fragmentos separados',Path(b['path']),None),('125 — base e grãos contínuos',Path(a['path']),None)],['A superfície contínua substitui só o estudo de fragmentos123; a variação120 fica intacta.','Janela e peitoril aprovados intactos; estudo sem integração no jogo nem aceite estético.'],432))
    p=OUT/'boards125.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'same_camera_light_actual_pairs':True,'actual125closed_reimport_both_views':True,'baseline123_reused_by_hash':True,'no_synthetic_images_presented_as_asset':True},indent=2,ensure_ascii=False),encoding='utf-8');print('SURFACE125_BOARDS_OK',p)


if __name__=='__main__':main()
