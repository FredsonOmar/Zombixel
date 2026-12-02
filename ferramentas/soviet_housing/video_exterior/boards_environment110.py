"""110 same-camera normal-only comparison, actual GLB captures and source reference."""
from pathlib import Path
import base64,hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'environment110'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)


def pair(paths):
    rows=[]
    for p in paths:
        m=json.loads(p.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'] and sha(m['record']['model'])==m['record']['model_sha256'];rows.append((m,row))
    a,b=[row for m,row in rows];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'] and rows[0][0]['lighting']==rows[1][0]['lighting'];return rows


def make(filename,size,items,footers,maxheight):
    board=Image.new('RGB',size,(244,243,239));d=ImageDraw.Draw(board);rows=[];column=size[0]//len(items)
    for i,(label,path,crop) in enumerate(items):
        assert d.textbbox((0,0),label,font=small)[2]<column-22
        with Image.open(path) as im:im.load();im=im.convert('RGB').crop(crop) if crop else im.convert('RGB')
        scale=min((column-24)/im.width,maxheight/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=12+i*column;d.text((x,15),label,font=small,fill=(28,33,35));board.paste(im,(x+(column-24-im.width)//2,52+(maxheight-im.height)//2));rows.append({'label':label,'path':str(path),'sha256':sha(path),'crop':crop,'display_size':im.size})
    for j,line in enumerate(footers):
        assert d.textbbox((0,0),line,font=small)[2]<size[0]-36;d.text((18,size[1]-60+29*j),line,font=small,fill=(43,48,50))
    p=OUT/filename;assert not p.exists();board.save(p,quality=95,subsampling=0);return {'path':str(p),'sha256':sha(p),'dimensions':board.size,'inputs':rows}


side=pair([BASE/'environment109/captures-side/after/manifest.json',OUT/'captures-side/after/manifest.json']);general=pair([BASE/'environment109/capture/manifest.json',OUT/'capture/manifest.json']);ref=ROOT/'docs/main/references/soviet-buildings/user-sliding-window-clear/user-window.png'
boards=[make('detalhe-grao110.jpg',(1200,700),[('Referência — reboco granulado',ref,(700,450,887,1150)),('Antes109 — relevo macio',Path(side[0][1]['path']),(500,0,1200,900)),('Agora110 — grãos irregulares',Path(side[1][1]['path']),(500,0,1200,900))],['109/110 com câmera e luz iguais. Apenas o mapa de normal do reboco frontal foi alterado.','Relevo aparente, sem deslocar a malha. Cor ainda fria; a textura não reproduz exatamente a referência.'],560),make('contexto-grao110.jpg',(1200,570),[(label,Path(general[i][1]['path']),None) for i,label in enumerate(('Antes109 — contexto','Agora110 — contexto'))],['Geometria, cor, iluminação, peitoril e folhas preservados. Os retornos claros mantêm o normal anterior.','Ganho de definição do grão, não aprovação estética ou prova de realismo; paleta e luz continuam diferentes.'],432)]
html=OUT/'mostrar-grao110.html';assert not html.exists();html.write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><style>img{display:block;width:100%;max-width:1200px;height:auto}</style>'+''.join('<img alt="'+Path(b['path']).stem+'" src="data:image/jpeg;base64,'+base64.b64encode(Path(b['path']).read_bytes()).decode('ascii')+'">' for b in boards)+'</html>',encoding='utf-8')
p=OUT/'board110.json';assert not p.exists();p.write_text(json.dumps({'boards':boards,'preview':str(html),'preview_sha256':sha(html),'fixed_camera_light_verified':True,'scope':'Twofinalactual110GLBreimportcaptures, close/general; both109baselineshashverifiedreused. No recolor/referencewarping. Onlymaterial74normaltexturechanged;allgeometry/albedo/roughnessexact. Rejecteduniform/polygontrialsnotshownascurrent.'},indent=2,ensure_ascii=False),encoding='utf-8');print('ENVIRONMENT110_BOARDS',[b['path'] for b in boards],html)
