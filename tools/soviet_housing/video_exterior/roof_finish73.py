"""Original granular roof-top albedo73, not photo pixels or new geometry."""
import copy
import numpy as np
from PIL import Image
from roof_finish72 import selected

NAME='primary_canopy_top_finish73'


def artwork(aged):
    size=768
    rng=np.random.default_rng(73141)
    # Detail at several small scales; intentionally no broad sinusoid/Gaussian
    # clouds from rejected72. This is colour, not manufactured physical relief.
    detail=np.zeros((size,size),float)
    for n,amplitude in ((32,1.0),(96,2.0),(256,3.0),(768,3.0)):
        pixels=np.clip(rng.normal(128,32,(n,n)),0,255).astype('uint8')
        layer=Image.fromarray(pixels).resize((size,size),Image.Resampling.BILINEAR)
        detail+=(np.asarray(layer,dtype=float)-128)/32*amplitude
    base=np.array((114,112,105) if aged else (139,136,127))
    rgb=base[None,None,:]+detail[:,:,None]
    # Broken connected coverage from several independent noise scales, not
    # separate round stamps. Darkening is bounded to avoid black polka dots.
    coverage=np.zeros((size,size),float)
    for n,weight in ((18,.30),(55,.25),(160,.30),(768,.15)):
        pixels=rng.integers(0,256,(n,n),dtype='uint8')
        layer=np.asarray(Image.fromarray(pixels).resize((size,size),Image.Resampling.BILINEAR),dtype=float)/255
        coverage+=(layer-.5)*weight
    alpha=np.clip((coverage-.08)*5,0,.24)*(1 if aged else .15)
    tint=np.array((67,70,56))
    rgb=rgb*(1-alpha[:,:,None])+tint[None,None,:]*alpha[:,:,None]
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype('uint8'))


def apply(model,groups,concrete,aged):
    old=groups[concrete];faces=[f for f in old if selected(f)]
    if len(faces)!=3 or sorted(map(len,faces))!=[3,3,4]:
        raise ValueError('Expected3existingtopfaces73')
    texture=model.texture('authored_granular_roof_albedo73',artwork(aged))
    material=copy.deepcopy(model.doc['materials'][concrete]);material['name']=NAME
    pbr=material['pbrMetallicRoughness'];pbr['baseColorFactor']=[1,1,1,1];pbr['baseColorTexture']={'index':texture}
    # Preserve all normal and roughness fields from the actual concrete slot71.
    material['extras']={'scope':'Only3existingroof-topfaces; original procedural granular basecolor73, UV0tile3 and original71normal/roughness retained. No new physicalrelief/photo-derivedpixels. Not realmaterialidentification.','method':'local_numpy_Pillow_no_external_generation'}
    new=len(model.doc['materials']);model.doc['materials'].append(material)
    groups[concrete]=[f for f in old if not selected(f)];groups[new]=faces
    return new
