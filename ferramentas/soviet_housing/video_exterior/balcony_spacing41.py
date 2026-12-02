"""Horizontal spacing refinement41; preserve40vertical map and36paint pixels.

Only frontbay13 lowpaintselection/UV follows new X; not a survey or cloned photo.
"""
import copy
from balcony_rhythm40 import selected as selected40,uv as uv40
from balcony_paint36 import paint,NAME,OLD

def selected(face):return selected40([ (p[0]+.45,p[1],p[2]) for p in face ])
def uv(p,n):return uv40((p[0]+.45,p[1],p[2]),n)

def attach(model,groups,components,aged):
    source=next(i for i,m in enumerate(model.doc['materials']) if m['name']==OLD)
    faces=[f for f in groups[source] if selected(f)]
    if not faces:raise RuntimeError('Missing41lowpanels')
    new=copy.deepcopy(model.doc['materials'][source]);new['name']=NAME
    new['pbrMetallicRoughness']['baseColorFactor']=[1.,1.,1.,1.]
    new['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('low_balcony_authored_paint36',paint(aged)),'texCoord':1}
    new['extras']={'scope':'Only bay13floor1three lowpanels; authored36albedo retained. UV1 follows41horizontalshift and40verticalrhythm/tallerpanel. Not video pixels, measuredspacing, realmaterial identification or calibratedcolor. Hiddenoppositeside artistic, inheritedroughness.'}
    index=len(model.doc['materials']);model.doc['materials'].append(new)
    groups[source]=[f for f in groups[source] if not selected(f)];groups[index]=faces
    hits=0
    for c in components:
        if c['name'] in ('low_open_front_panel','low_open_side_panel'):
            if c['material']!=OLD:raise RuntimeError('Unexpected paint role')
            c['material']=NAME;hits+=1
    if hits!=3:raise RuntimeError('Expected3lowpanels')
    return index
