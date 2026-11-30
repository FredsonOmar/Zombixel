"""122 close-only polarity comparison; no full-view presentation fabricated."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment122';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def make(name,size,items,footers,height):
    im=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(im);column=size[0]//len(items);rows=[]
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=font)[2]<column-22
        with Image.open(path) as src:src.load();src=src.convert('RGB');src=src.crop(crop) if crop else src
        s=min((column-24)/src.width,height/src.height);src=src.resize((round(src.width*s),round(src.height*s)),Image.Resampling.LANCZOS);d.text((12+i*column,15),label,font=font,fill=(28,33,35));im.paste(src,(12+i*column+(column-24-src.width)//2,52+(height-src.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_dimensions':src.size})
    for i,text in enumerate(footers):assert d.textbbox((0,0),text,font=font)[2]<size[0]-36;d.text((18,size[1]-60+29*i),text,font=font,fill=(43,48,50))
    p=OUT/name;assert not p.exists();im.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':size,'inputs':rows}


def main():
    c=json.loads((OUT/'claim-candidate122.json').read_text());m=json.loads((OUT/'capture-grain/after/manifest.json').read_text());b=json.loads(Path(m['control_manifest']).read_text());a,old=m['record']['renders'][0],b['record']['renders'][0]
    for row in (a,old):assert sha(row['path'])==row['sha256']
    assert a['camera_xyz']==old['camera_xyz'] and a['target_xyz']==old['target_xyz'];assert sha(m['record']['model'])==m['record']['model_sha256']
    boards=[make('detalhe-polaridade122.jpg',(1200,700),[('Referência — outra luz/perspectiva',Path(c['reference']),(60,100,620,1050)),('121 — sinal anterior',Path(old['path']),(500,0,1200,900)),('122 — sinal vertical corrigido',Path(a['path']),(500,0,1200,900))],['Mesma forma, cor, força e luz no A/B. Mudou só o canal verde do mapa de normais.','Correção de sombreado, não geometria: ainda faltam projeção e oclusão do agregado da referência.'],560)]
    report=json.loads(Path(c['polarity_control']).read_text());rows={x['case']:x for x in report['rows']};boards.append(make('controle-convexo122.jpg',(1200,470),[(label,Path(rows[case]['render']),None) for case,label in [('geometry','Controle: relevo convexo real'),('normal_current','Mapa com sinal anterior'),('normal_flip_green','Mapa com sinal corrigido')]],['Cores codificam normais em espaço mundo. É um ensaio sintético, não um novo modelo do prédio.','O sinal corrigido acompanha o controle geométrico; isso não mede semelhança com o reboco.'],340))
    p=OUT/'boards122.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'same_camera_light_close_pair':True,'actual122closed_reimport':True,'general_view_rendered':False,'synthetic_control_separate_from_actual_model':True},indent=2,ensure_ascii=False),encoding='utf-8');print('POLARITY122_BOARDS_OK',p)


if __name__=='__main__':main()
