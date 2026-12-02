"""Authoral nonsemantic marks on one existing notice face; never a photo copy."""
import copy
from PIL import Image,ImageDraw,ImageFilter
NAME='primary_notice_front_detail58'

def artwork():
    # White background retains the existing paper baseColorFactor. Bounded gray
    # divisions and a dark field approximate visible masses, not text or a code.
    image=Image.new('RGB',(256,256),(255,255,255));draw=ImageDraw.Draw(image)
    draw.rectangle((16,16,239,239),outline=(159,159,153),width=3)
    draw.rectangle((23,23,232,232),outline=(224,224,218),width=2)
    draw.rectangle((31,34,224,50),fill=(133,133,127))
    draw.rectangle((34,61,220,65),fill=(191,191,185))
    draw.rectangle((134,108,215,204),fill=(44,47,44))
    for x0,y0,x1,y1 in ((35,85,213,88),(35,100,111,103),(36,119,116,122),(36,137,106,140),(35,155,116,158),(35,176,103,179),(35,196,116,199),(35,218,210,221)):
        draw.rectangle((x0,y0,x1,y1),fill=(151,152,146))
    return image.filter(ImageFilter.GaussianBlur(.45))

def selected(face):
    # Existing box: X5.71/Y1.96/Z4.752, .29/.32/.014. Only central +Z face,
    # not bevels/back/edge caps or other blank notices sharing paper material.
    return all(5.56499<=p[0]<=5.85501 and 1.79999<=p[1]<=2.12001 and abs(p[2]-4.759)<1e-7 for p in face)

def uv(p):return ((p[0]-5.565)/.29,(2.12-p[1])/.32)

def attach(model,groups,components,paper):
    faces=[f for f in groups[paper] if selected(f)]
    if len(faces)!=2 or any(len(f)!=3 for f in faces):raise RuntimeError('Expected two existing primary notice front triangles58: '+str(len(faces)))
    material=copy.deepcopy(model.doc['materials'][paper]);material['name']=NAME
    material['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('primary_notice_authoral_marks58',artwork()),'texCoord':1}
    material['extras']={'scope':'Onlyprimarylowernoticeflatfront. Authoralnonsemanticgraydivisionsanddarkrightfield, notreadabletext/symbols/photocopy/realdeviceidentity. Oldpaperbasefactorandroughnessretained; noemission/relief.'}
    index=len(model.doc['materials']);model.doc['materials'].append(material)
    groups[paper]=[f for f in groups[paper] if not selected(f)];groups[index]=faces
    changed=0
    for c in components:
        if c['name']=='primary_notice_lower_blank':c['material']=NAME;changed+=1
    if changed!=1:raise RuntimeError('Expected one primary notice component58')
    return index
