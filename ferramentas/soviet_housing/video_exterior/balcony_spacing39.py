"""Coherent right-front spacing trial, not a survey or free floating translation.

Move the bay13 openings/back and projections together, keep back Z and heights.
Only the bay12/13 shared wall partition and associated paint/joints adapt.
"""
import copy
from balcony_paint36 import paint,selected as old_selected,NAME,OLD
from balcony_depth38 import low_paint_uv

def shifted_paint_uv(p,n):return low_paint_uv((p[0]+.8,p[1],p[2]),n)
def selected(face):return old_selected([(p[0]+.8,p[1],p[2]) for p in face])

def attach(model,groups,components,aged):
    source=next(i for i,m in enumerate(model.doc['materials']) if m['name']==OLD)
    faces=[f for f in groups[source] if selected(f)]
    if not faces:raise RuntimeError('No shifted low balcony panels in selected envelope')
    new=copy.deepcopy(model.doc['materials'][source]);new['name']=NAME
    new['pbrMetallicRoughness']['baseColorFactor']=[1.,1.,1.,1.]
    new['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('low_balcony_authored_paint36',paint(aged)),'texCoord':1}
    new['extras']={'scope':'Only bay13floor1three lowpanels; authored36brown/pale albedo retained, not video pixels, material identification or calibrated color. UV1 tracks39horizontalshift; hidden opposite side artistic. Geometry/UV0 change with coherent aperture/stack spacing; inherited roughness and valid derived tangents.'}
    index=len(model.doc['materials']);model.doc['materials'].append(new)
    groups[source]=[f for f in groups[source] if not selected(f)];groups[index]=faces
    hits=0
    for c in components:
        if c['name'] in ('low_open_front_panel','low_open_side_panel'):
            if c['material']!=OLD:raise RuntimeError('Unexpected low panel material')
            c['material']=NAME;hits+=1
    if hits!=3:raise RuntimeError('Expected exactly three shifted low panels')
    return index
