"""101 clearreference/old/current boards and actualexporttopsectiondiagram."""
from pathlib import Path
import hashlib,json,runpy
from PIL import Image,ImageDraw,ImageFont
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-housing-video-exterior/review-65';OUT=BASE/'sliding-window101'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert sha(c['reference'])==c['reference_sha256'];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
items=[('Referência nítida fornecida',Path(c['reference']),(100,135,790,1495))];manifests=[]
for label,path in [('Antes — versão 100',BASE/'window-sill100/captures/after/detail/manifest.json'),('Agora — versão 101',OUT/'captures/after/detail/manifest.json')]:
    m=json.loads(path.read_text());row=m['record']['renders'][0];assert sha(row['path'])==row['sha256'];assert sha(m['record']['model'])==m['record']['model_sha256'];items.append((label,Path(row['path']),(395,80,905,785)));manifests.append(m)
a,b=[m['record']['renders'][0] for m in manifests];assert a['camera_xyz']==b['camera_xyz'] and a['target_xyz']==b['target_xyz'];assert manifests[0]['lighting']==manifests[1]['lighting']
board=Image.new('RGB',(1200,800),(244,243,239));draw=ImageDraw.Draw(board);draw.text((18,12),'Correção da primeira janela — folhas de correr 101',font=font,fill=(25,28,29));rows=[]
for i,(label,p,crop) in enumerate(items):
    with Image.open(p) as im:im.load();im=im.convert('RGB').crop(crop)
    factor=min(365/im.width,610/im.height);image=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS);x=15+400*i;draw.text((x,55),label,font=font,fill=(30,35,36));board.paste(image,(x+(370-image.width)//2,91+(610-image.height)//2));rows.append({'label':label,'source':str(p),'sha256':sha(p),'crop':crop,'resized':[image.width,image.height]})
draw.text((18,714),'Duas folhas em planos distintos, encontro central sobreposto; sem divisor fixo antigo.',font=small,fill=(48,52,54))
draw.text((18,744),'Vão do prédio preservado. A referência nova orienta o encaixe; não altera a proporção do vão.',font=small,fill=(48,52,54))
draw.text((18,773),'Representação fechada estática; sem animação, ferragens ocultas ou mecanismo validado.',font=small,fill=(48,52,54))
main=OUT/'comparacao-correr101.jpg';assert not main.exists();board.save(main,quality=94,subsampling=0)
zoom=Image.new('RGB',(1200,580),(244,243,239));draw=ImageDraw.Draw(zoom);draw.text((18,12),'Encontro central — inspeção oblíqua do modelo real',font=font,fill=(25,28,29));zr=[]
for i,(case,label) in enumerate((('before','Antes — versão 100'),('after','Agora — versão 101'))):
    p=OUT/'captures'/case/'depth_oblique/manifest.json';m=json.loads(p.read_text());r=m['record']['renders'][0];assert sha(r['path'])==r['sha256'];crop=(430,170,750,830)
    with Image.open(r['path']) as im:im.load();im=im.convert('RGB').crop(crop);scale=min(550/im.width,420/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
    x=15+600*i;draw.text((x,57),label,font=font,fill=(30,35,36));zoom.paste(im,(x+(570-im.width)//2,95));zr.append({'label':label,'source':r['path'],'sha256':r['sha256'],'crop':crop,'resized':[im.width,im.height]})
draw.text((18,533),'Câmera adicional para profundidade; mesma câmera/luz no A/B, não é a câmera da referência.',font=small,fill=(48,52,54))
close=OUT/'encontro-correr101.jpg';assert not close.exists();zoom.save(close,quality=94,subsampling=0)
# ActualGLB crosssections, no constructiontable or inventedmechanismdrawing.
h=runpy.run_path(str(ROOT/'ferramentas/soviet_housing/video_exterior/build_bulb81.py'));rd=runpy.run_path(str(ROOT/'ferramentas/soviet_housing/video_exterior/build_door86.py'))['accessor']
section=Image.new('RGB',(1200,470),(244,243,239));d=ImageDraw.Draw(section);d.text((18,12),'Corte horizontal das folhas exportadas — diagrama técnico, não render',font=font,fill=(25,28,29));sectionrows=[]
for model,label,py in ((Path(c['source_models'][0]['path']),'Antes 100 — panos no mesmo plano',112),(OUT/'candidate/closed/bloco_baixo_video_envelhecido.glb','Agora 101 — panos deslocados em profundidade',290)):
    doc,blob=h['read'](model);segments=[]
    for mesh in doc['meshes']:
        for pr in mesh['primitives']:
            role=doc['materials'][pr['material']]['name'];isprofile=mesh['name'].startswith(('first_window99_','first_window101_'));isglass=role in ('first_window98_left_glazing','first_window98_right_glazing')
            if not isprofile and not isglass:continue
            ps=rd(doc,blob,pr['attributes']['POSITION']);ix=rd(doc,blob,pr['indices']).reshape(-1,3)
            for tri in ps[ix]:
                hits=[]
                for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                    if (a[1]-4.72)*(b[1]-4.72)<0:
                        p=a+(b-a)*((4.72-a[1])/(b[1]-a[1]));hits.append(p)
                if len(hits)==2:segments.append((isglass,hits))
    assert segments;d.text((18,py-32),label,font=font,fill=(30,35,36))
    for glass,pts in segments:
        xy=[(100+(float(p[0])-6.90)*800,py+100-(float(p[2])-4.10)*750) for p in pts];d.line(xy,fill=(25,106,149) if glass else (130,139,142),width=4 if glass else 3)
    sectionrows.append({'model':str(model),'sha256':sha(model),'cut_world_y':4.72,'intersected_triangle_segments':len(segments)})
d.text((18,430),'Azul: vidro. Cinza: perfil da folha. Eixos X/Z com escalas diferentes para tornar o desnível visível.',font=small,fill=(48,52,54))
cut=OUT/'corte-folhas101.png';assert not cut.exists();section.save(cut)
p=OUT/'board101.json';assert not p.exists();p.write_text(json.dumps({'boards':[{'path':str(main),'sha256':sha(main),'dimensions':board.size,'items':rows},{'path':str(close),'sha256':sha(close),'dimensions':zoom.size,'items':zr},{'path':str(cut),'sha256':sha(cut),'dimensions':section.size,'items':sectionrows}],'scope':'Sharpuserreferencecropped/resized; sourceidentitynotclaimed. Existingbuildingopeningproportionretained, notglobalphotoequivalence. Baseline100wholewindowcapturehashverified/reused, current101realGLBrenders. Crosssectioniscomputedtriangleintersectionatspecifiedheight, differentaxisdisplaysteps, notengineeringorfunctionaldiagram.'},indent=2,ensure_ascii=False),encoding='utf-8');print('SLIDE101_BOARDS',main,close,cut)
