"""One front column's authored vertical rhythm, top anchored, not real floors.

Not a structural model or interior-clearance specification. Mesh collection
maps existing geometry before UV/tangent export; other columns are untouched.
"""
import copy
from balcony_paint36 import paint,NAME,OLD
from balcony_spacing39 import selected as selected39

def map_y(y):return 14.05+.9*(y-14.05)
def inverse_y(y):return 14.05+(y-14.05)/.9

def selected(face):
    # Taller panel now ends at pre-transform4.43, retaining base3.59.
    return all(11.529<=p[0]<=13.871 and map_y(3.589)<=p[1]<=map_y(4.431) and 4.479<=p[2]<=5.301 for p in face)

def uv(p,n):
    u=(p[0]-11.53)/2.34 if abs(n[2])>.45 and p[2]>5.219 else .92
    return (u,(4.43-inverse_y(p[1]))/.84)

def low_guard(b,x,y,front,back,width,panel,steel):
    depth=front-back
    b('low_open_front_panel',x,y+.76,front,width,.84,.08,panel)
    for side in (-1,1):b('low_open_side_panel',x+side*(width/2-.04),y+.76,(front+back)/2,.08,.84,depth,panel)
    b('low_open_front_handrail',x,y+1.58,front,width+.08,.045,.055,steel)
    for j in range(11):b('low_open_front_baluster',x-width*.45+j*width*.09,y+1.38,front,.022,.40,.025,steel)
    for side in (-1,1):
        b('low_open_corner_post',x+side*width/2,y+1.37,front,.045,.44,.055,steel)
        b('low_open_side_handrail',x+side*width/2,y+1.58,(front+back)/2,.045,.045,depth,steel)
        for fraction in (.12,.37,.62,.87):b('low_open_side_baluster',x+side*width/2,y+1.38,back+depth*fraction,.022,.40,.025,steel)

def attach(model,groups,components,aged):
    source=next(i for i,m in enumerate(model.doc['materials']) if m['name']==OLD)
    faces=[f for f in groups[source] if selected(f)]
    if not faces:raise RuntimeError('No rhythm40lowpanel faces')
    new=copy.deepcopy(model.doc['materials'][source]);new['name']=NAME
    new['pbrMetallicRoughness']['baseColorFactor']=[1.,1.,1.,1.]
    new['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('low_balcony_authored_paint36',paint(aged)),'texCoord':1}
    new['extras']={'scope':'Only bay13floor1three lowpanels; authored36brown/pale albedo unchanged. UV1 tracks39X and40topanchoredverticalrhythm/tallerlowpanel. Not video pixels/material identification/calibratedcolor or measured floor heights. Hiddenopposite artistic; inheritedroughness.'}
    index=len(model.doc['materials']);model.doc['materials'].append(new)
    groups[source]=[f for f in groups[source] if not selected(f)];groups[index]=faces
    hits=0
    for c in components:
        if c['name'] in ('low_open_front_panel','low_open_side_panel'):
            if c['material']!=OLD:raise RuntimeError('Unexpected material')
            c['material']=NAME;hits+=1
    if hits!=3:raise RuntimeError('Expected three low panels')
    return index
