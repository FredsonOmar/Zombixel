"""Authored static sky/foliage color hint for ONE existing visible pane.

This is deliberately not a physical/dynamic reflection or a photo projection.
No image files, video frames, hidden room geometry or external services are read.
"""
import copy,math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
NAME='primary_equipment_window_static_hint'
OLD='window_glazing_2'
LOW=(4.025,5.4,4.141);HIGH=(5.375,6.55,4.159)
def selected(face):
    return all(all(LOW[i]-1e-7<=p[i]<=HIGH[i]+1e-7 for i in range(3)) for p in face)
def uv(p):return ((p[0]-LOW[0])/(HIGH[0]-LOW[0]),(HIGH[1]-p[1])/(HIGH[1]-LOW[1]))
def paint():
    size=512;rng=random.Random(330617)
    yy,xx=np.mgrid[:size,:size];v=yy/(size-1);u=xx/(size-1)
    gray=204-68*v+6*np.sin(u*2.4+v*.6)
    sky=np.stack((gray*.98,gray,gray*1.005),axis=2)
    shade=Image.new('L',(size,size),0);draw=ImageDraw.Draw(shade)
    # Broad connected masses, not a uniform sprinkle on a pale sheet.
    for cx,cy,rx,ry in ((-12,200,72,102),(28,300,90,94),(82,410,105,100),(238,513,168,80),(480,388,70,150)):
        for _ in range(35):
            x=cx+rng.gauss(0,rx*.45);y=cy+rng.gauss(0,ry*.40)
            sx=rng.uniform(10,30);sy=rng.uniform(8,22)
            draw.ellipse((x-sx,y-sy,x+sx,y+sy),fill=rng.randint(225,255))
    # Coherent branches and foliage masses are authorial environmental hints,
    # not a recovered reflected tree/species or its location relative to facade.
    tips=[]
    for branch in range(9):
        bx=110+rng.uniform(-80,80);by=570
        tx=rng.uniform(-30,290);ty=rng.uniform(70,405)
        path=[(bx,by),((bx+tx)/2+rng.uniform(-25,25),(by+ty)/2),(tx,ty)]
        draw.line(path,fill=rng.randint(235,255),width=rng.randint(4,10),joint='curve')
        for t in (.35,.55,.72,.87,1.0):
            px=bx+(tx-bx)*t;py=by+(ty-by)*t
            ex=px+rng.uniform(-70,70);ey=py-rng.uniform(5,70)
            draw.line([(px,py),(ex,ey)],fill=rng.randint(225,255),width=rng.randint(1,4));tips.append((ex,ey))
        tips.append((tx,ty))
    for cx,cy in tips:
        for _ in range(rng.randint(15,29)):
            x=cx+rng.gauss(0,25);y=cy+rng.gauss(0,22);radius=rng.uniform(3,11)
            points=[(x+math.cos(i*math.tau/7)*radius*rng.uniform(.65,1.25),y+math.sin(i*math.tau/7)*radius*.6*rng.uniform(.6,1.2)) for i in range(7)]
            draw.polygon(points,fill=rng.randint(215,255))
    shade=shade.filter(ImageFilter.GaussianBlur(1.15));mask=np.asarray(shade,float)/255
    dark=np.stack((np.full_like(mask,17),np.full_like(mask,24),np.full_like(mask,18)),axis=2)
    result=sky*(1-mask[:,:,None])+dark*mask[:,:,None]
    return Image.fromarray(np.uint8(np.clip(np.rint(result),0,255)))
def attach(model,groups,components):
    source=next(i for i,m in enumerate(model.doc['materials']) if m['name']==OLD)
    picked=[f for f in groups[source] if selected(f)]
    if not picked:raise RuntimeError('Missing exact visible equipment window glass')
    new=copy.deepcopy(model.doc['materials'][source]);new['name']=NAME
    new['pbrMetallicRoughness']['baseColorFactor'][:3]=[1.,1.,1.]
    new['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('authored_static_sky_foliage_hint33',paint()),'texCoord':1}
    new['extras']={'scope':'ONE visible equipment-window pane, authored static sky-foliage color hint. Not real-time reflection, photo texture, species/location reconstruction, physical glass or interior. Inherited alpha/roughness/metallic; UV1 only on reassigned faces.'}
    index=len(model.doc['materials']);model.doc['materials'].append(new)
    groups[source]=[f for f in groups[source] if not selected(f)];groups[index]=picked
    found=0
    for c in components:
        if c['name']=='glass' and c['material']==OLD and all(abs(a-b)<1e-7 for a,b in zip(c['center'],(4.7,5.975,4.15))):c['material']=NAME;found+=1
    if found!=1:raise RuntimeError('Expected one equipment-window component')
    return index
