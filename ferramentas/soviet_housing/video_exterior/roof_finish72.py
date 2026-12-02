"""Authored local roof-top albedo study; no reference pixels or geometry edits."""
import copy
import numpy as np
from PIL import Image

NAME='primary_canopy_top_finish72'


def selected(face):
    if not all(5.3399<=p[0]<=9.6601 and 4.0499<=p[2]<=6.0601 for p in face):
        return False
    for x,y,z in face:
        fall=.12/ .69*max(0,5.89-x,x-9.11)
        if abs(y-(3.13+.25*(z-4.05)/2.01-fall))>1e-7:
            return False
    return True


def artwork(aged):
    size=768
    y,x=np.mgrid[0:size,0:size].astype(float)/size
    rng=np.random.default_rng(7219)
    broad=np.zeros_like(x)
    medium=np.zeros_like(x)
    for frequency,amplitude in ((1,.65),(2,.32),(3,.20),(6,.12),(11,.06)):
        phase=rng.uniform(0,6.283,2)
        broad+=amplitude*np.sin(2*np.pi*(frequency*x+.5*np.sin(2*np.pi*y))+phase[0])*np.cos(2*np.pi*frequency*y+phase[1])
    for _ in range(45):
        cx,cy=rng.random(2);sx,sy=rng.uniform(.015,.09,2)
        dx=np.minimum(abs(x-cx),1-abs(x-cx));dy=np.minimum(abs(y-cy),1-abs(y-cy))
        medium+=rng.uniform(-1.5,1)*np.exp(-.5*((dx/sx)**2+(dy/sy)**2))
    grain=rng.normal(0,2.0,x.shape)
    # Low-contrast warm/olive variation observed in the supplied top view;
    # not a declaration of material species, moisture or physical relief.
    variation=(broad*15+medium*12)*(1 if aged else .45)+grain
    base=np.array((110,108,99) if aged else (135,132,123))
    rgb=base[None,None,:]+variation[:,:,None]
    olive=np.clip(-medium-.3,0,1)*(1 if aged else .20)
    rgb[:,:,0]-=olive*5;rgb[:,:,1]-=olive*1;rgb[:,:,2]-=olive*11
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype('uint8'),'RGB')


def apply(model,groups,concrete,aged):
    old=groups[concrete]
    faces=[face for face in old if selected(face)]
    if len(faces)!=3 or sorted(map(len,faces))!=[3,3,4]:
        raise ValueError('Expected centre quad and two wing top triangles72: '+str([len(f) for f in faces]))
    texture=model.texture('authored_roof_top_albedo72',artwork(aged))
    material=copy.deepcopy(model.doc['materials'][concrete])
    material['name']=NAME
    pbr=material['pbrMetallicRoughness']
    pbr['baseColorFactor']=[1,1,1,1]
    pbr['baseColorTexture']={'index':texture}
    pbr['roughnessFactor']=.95
    if 'normalTexture' in material:material['normalTexture']['scale']=.12
    material['extras']={'scope':'Original procedural base-color for3existingroof-topfaces only72. Same UV0tile3 and other map bindings retained; normal scale.12. No photo-derived texture or new relief, not verified real material.','method':'local_numpy_Pillow_no_external_generation'}
    new=len(model.doc['materials']);model.doc['materials'].append(material)
    groups[concrete]=[face for face in old if not selected(face)]
    groups[new]=faces
    return new
