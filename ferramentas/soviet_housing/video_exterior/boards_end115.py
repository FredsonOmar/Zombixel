"""115 direct marked-region before/after, exact model/render binding."""
from pathlib import Path
import hashlib,json,base64
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment115';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();c=json.loads((OUT/'claim.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)


def load(view):
    p=OUT/('capture-'+view)/'manifest.json';m=json.loads(p.read_text());b=json.loads(Path(m['source_manifest']).read_text());assert sha(m['source_manifest'])==m['source_manifest_sha256'];rows=[b['record']['renders'][0],m['record']['renders'][0]]
    for manifest in (b,m):assert sha(manifest['record']['model'])==manifest['record']['model_sha256']
    for row in rows:assert sha(row['path'])==row['sha256']
    for k in ('camera_xyz','target_xyz'):assert rows[0][k]==rows[1][k]
    return rows


def board(name,items,size,height,notes):
    canvas=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(canvas);cw=size[0]//len(items);inputs=[]
    for i,(label,p,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=font)[2]<cw-20;d.text((12+i*cw,12),label,font=font,fill=(28,33,35))
        with Image.open(p) as img:img.load();img=img.convert('RGB');img=img.crop(crop) if crop else img
        s=min((cw-24)/img.width,height/img.height);img=img.resize((round(img.width*s),round(img.height*s)),Image.Resampling.LANCZOS);canvas.paste(img,(i*cw+12+(cw-24-img.width)//2,50+(height-img.height)//2));inputs.append({'path':str(p),'sha256':sha(p),'crop':crop,'label':label})
    for i,text in enumerate(notes):assert d.textbbox((0,0),text,font=font)[2]<size[0]-30;d.text((15,size[1]-65+i*29),text,font=font,fill=(28,33,35))
    p=OUT/name;assert not p.exists();canvas.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'inputs':inputs,'dimensions':size}


close=load('end');general=load('general');crop=(470,350,770,640);boards=[board('correcao-contato115.jpg',[('Referência',Path(c['reference']),None),('Recorte114 — rejeitado',Path(close[0]['path']),crop),('Perfil115',Path(close[1]['path']),crop)],(1200,490),350,['Corpo fechado, sem o vão anterior; apenas a borda lateral fica em ressalto.','Janela preservada. Referência pequena ampliada para comparação, sem recuperar novos detalhes.']),board('contexto-contato115.jpg',[('Recorte114 — rejeitado',Path(general[0]['path']),None),('Perfil115',Path(general[1]['path']),None)],(1200,560),432,['Mudança local no peitoril direito; não é uma alteração das folhas da janela.','Modelo procedural local. Sem reconstrução de encaixes ocultos nem integração no jogo.'])];html=OUT/'mostrar-contato115.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8');p=OUT/'boards115.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'camera_light_equal_per_pair':True,'small_reference_shown_only_for_visible_profile_no_hidden_inference':True},indent=2,ensure_ascii=False),encoding='utf-8');print('CONTACT115_BOARDS_OK',html)
