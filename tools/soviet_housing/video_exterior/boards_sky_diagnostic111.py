"""111 sky-chroma diagnostic, same exact110 model; not a new material revision."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment111'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def pair(old,new):
    rows=[]
    for p in (old,new):
        m=json.loads(p.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];rows.append((m,row))
    a,b=[row for m,row in rows];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert rows[0][0]['record']['model_sha256']==rows[1][0]['record']['model_sha256'];assert rows[1][0]['allowed_difference_proof']['exact_except_sky_chroma_and_owned_output_path'];return rows


def make(filename,size,items,footers,maxheight):
    board=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(board);rows=[];column=size[0]//len(items)
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=small)[2]<column-22
        with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop) if crop else im.convert('RGB')
        scale=min((column-24)/im.width,maxheight/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=12+i*column;d.text((x,15),label,font=small,fill=(28,33,35));board.paste(im,(x+(column-24-im.width)//2,52+(maxheight-im.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
    for j,line in enumerate(footers):
        assert d.textbbox((0,0),line,font=small)[2]<size[0]-36;d.text((18,size[1]-60+29*j),line,font=small,fill=(43,48,50))
    p=OUT/filename;assert not p.exists();board.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows}


general=pair(BASE/'environment110/capture/manifest.json',OUT/'capture-general/manifest.json');grain=pair(BASE/'environment110/captures-side/after/manifest.json',OUT/'capture-grain/manifest.json');ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png'
boards=[make('comparacao-luz111.jpg',(1200,570),[(label,Path(general[i][1]['path']),None) for i,label in enumerate(('110 — céu colorido original','111 — diagnóstico: céu sem cor'))],['Mesmo GLB, materiais, câmera, sol e exposição. Só a cor do céu foi neutralizada antes de iluminar.','Vista de diagnóstico, não repintura nem luz real recuperada. A comparação original110 foi preservada.'],432),make('detalhe-luz111.jpg',(1200,700),[('Referência — outra luz/perspectiva',ref,(700,450,887,1150)),('110 — iluminação original',Path(grain[0][1]['path']),(500,0,1200,900)),('111 — diagnóstico do mesmo GLB',Path(grain[1][1]['path']),(500,0,1200,900))],['A mudança de tom ocorre sem editar o albedo. Não comprova pigmento, branco calibrado ou luz da foto.','O grão, a densidade dos agregados e os detalhes do entorno ainda não reproduzem a referência.'],560)]
html=OUT/'mostrar-luz111.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8')
p=OUT/'board111.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'same_camera_model_sun_exposure_verified':True,'identical_lighting':False,'only_changed_lighting_property':'sky_color_rgb_to_bw','model_modified':False,'scope':'Twoactual111GLBreimportdiagnosticcapturesonunchanged110GLB;110baselineshashverifiedreused. No image recolor/whitebalance, sky-chroma changedinrenderworldonly. Notnewmaterial/canonicalrendererorphysicalreferencecalibration.'},indent=2,ensure_ascii=False),encoding='utf-8');print('SKY111_BOARDS',[b['path'] for b in boards],html)
