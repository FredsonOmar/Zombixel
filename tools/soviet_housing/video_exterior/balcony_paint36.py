"""Authored low-balcony paint, not sampled video pixels or material identification.

Only three low panels at bay13/floor1. Brown return and a broad pale left
front area are suggested by visible pixels; hidden opposite side is artistic.
No new displacement, corrosion topology, seams or physical wood are implied.
"""
import copy
import numpy as np
from PIL import Image,ImageFilter
NAME='primary_low_balcony_brown_pale_paint'
OLD='panel_3'
LOW=(12.329,3.589,4.479);HIGH=(14.671,4.251,5.821)
def selected(face):
    return all(all(LOW[i]<=p[i]<=HIGH[i] for i in range(3)) for p in face)
def uv(p,n):
    # UV1 only; the inherited UV0 and its tangent basis remain unchanged.
    u=(p[0]-12.33)/2.34 if abs(n[2])>.45 and p[2]>5.739 else .92
    return (u,(4.25-p[1])/.66)
def paint(aged):
    w,h=512,256;yy,xx=np.mgrid[:h,:w];u=xx/(w-1);v=yy/(h-1)
    rng=np.random.default_rng(360117)
    fine=Image.fromarray(np.uint8(rng.integers(100,156,(h,w),dtype=np.uint8))).filter(ImageFilter.GaussianBlur(.8))
    grain=(np.asarray(fine,dtype=float)-127.5)*.07
    variation=2.0*np.sin(u*17+v*4)+1.5*np.sin(u*43-v*9)+grain
    boundary=.48+.002*np.sin(v*15)+.0015*np.sin(v*43)
    pale=u<boundary
    light=np.array([180,179,163] if aged else [201,201,186],float)
    brown=np.array([117,93,74] if aged else [141,115,91],float)
    rgb=np.where(pale[:,:,None],light,brown)+variation[:,:,None]
    return Image.fromarray(np.uint8(np.clip(np.rint(rgb),0,255)))
def attach(model,groups,components,aged):
    source=next(i for i,m in enumerate(model.doc['materials']) if m['name']==OLD)
    faces=[f for f in groups[source] if selected(f)]
    if not faces:raise RuntimeError('No low balcony panels in exact selected envelope')
    new=copy.deepcopy(model.doc['materials'][source]);new['name']=NAME
    new['pbrMetallicRoughness']['baseColorFactor']=[1.,1.,1.,1.]
    new['pbrMetallicRoughness']['baseColorTexture']={'index':model.texture('low_balcony_authored_paint36',paint(aged)),'texCoord':1}
    new['extras']={'scope':'Only bay13floor1three lowpanels; authored brown/pale color distribution, UV1. Not video pixels, wood identification, calibrated paint color, shadow or physical damage. Hidden opposite side artistic. Inherited roughness, unchanged geometry/UV0/tangents.'}
    index=len(model.doc['materials']);model.doc['materials'].append(new)
    groups[source]=[f for f in groups[source] if not selected(f)];groups[index]=faces
    hits=0
    for c in components:
        if c['name'] in ('low_open_front_panel','low_open_side_panel'):
            if c['material']!=OLD:raise RuntimeError('Unexpected low panel material')
            c['material']=NAME;hits+=1
    if hits!=3:raise RuntimeError('Expected exactly three low panels')
    return index
