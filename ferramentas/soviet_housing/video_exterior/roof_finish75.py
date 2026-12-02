"""Local top-only dirt coverage75; original grain/tint remain74. No reference-photo pixels.
Existing project texture supplies fine grain; dirt coverage is authored locally.
UV0/normal/roughness and geometry remain71. Additional UV1 only on4toptriangles.
"""
import copy
import numpy as np
from PIL import Image
from materials import tinted_scan
from roof_finish72 import selected

NAME='primary_canopy_top_finish75'
BOUNDS=(5.30,9.70,4.05,6.06)


def uv(point):
    x,y,z=point
    return ((x-5.30)/4.40,(z-4.05)/2.01)


def artwork(aged):
    width,height=1024,512
    yy,xx=np.mgrid[0:height,0:width]
    x=5.30+(xx+.5)/width*4.40
    z=4.05+(yy+.5)/height*2.01
    # Same original grained project map, repainted without using reference pixels.
    base=np.asarray(tinted_scan('concrete_floor_worn_001',
                               (120,116,104) if aged else (140,137,127),1.35),dtype=float)
    ix=np.floor(np.mod(x/3,1)*base.shape[1]).astype(int)
    iy=np.floor(np.mod(z/3,1)*base.shape[0]).astype(int)
    rgb=base[iy,ix].copy()
    rng=np.random.default_rng(74021)
    field=np.zeros((height,width),float)
    for nx,ny,weight in ((13,9,.38),(41,23,.31),(127,63,.21),(1024,512,.10)):
        noise=rng.integers(0,256,(ny,nx),dtype=np.uint8)
        layer=np.asarray(Image.fromarray(noise).resize((width,height),Image.Resampling.BILINEAR),float)/255
        field+=weight*layer
    # Visible rear and side trim proximity, not inferred moisture/drainage.
    centre=(x>=5.89)&(x<=9.11)
    side_distance=np.where(centre,np.minimum(x-5.89,9.11-x),
                           np.minimum(abs(x-5.89),abs(x-9.11)))
    rear=np.exp(-abs(z-4.54)/.13)
    front=np.exp(-abs(z-6.03)/.12)
    seams=np.exp(-abs(side_distance)/.10)
    broken=np.clip((field-.43)*5,0,1)
    edge=np.clip(.65*rear+.45*seams+.20*front,0,.85)
    alpha=np.clip(edge*broken*(1 if aged else .16),0,.28)
    tint=np.array((59,64,43))
    rgb=rgb*(1-alpha[:,:,None])+tint[None,None,:]*alpha[:,:,None]
    # Small dark flecks preserve grain without the circular polka-dot trial73.
    fine=rng.random((height,width))
    speck=np.clip((fine-.965)*26,0,1)*(.25+.75*broken)*(1 if aged else .2)
    rgb-=speck[:,:,None]*np.array((17,16,14))
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype(np.uint8),'RGB')


def apply(model,groups,concrete,aged):
    old=groups[concrete]
    faces=[face for face in old if selected(face)]
    if len(faces)!=3 or sorted(map(len,faces))!=[3,3,4]:
        raise ValueError('Expected three unchanged canopy top faces75')
    material=copy.deepcopy(model.doc['materials'][concrete])
    material['name']=NAME
    texture=model.texture('authored_edge_grime_roof_top75',artwork(aged))
    material['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1]
    material['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':1}
    material['extras']={'scope':'3existingtopfaces4triangles only75; no independent interior darkening, edge alpha capped.28. UV1localatlas; UV0and original71normal/roughness unchanged. Authorial colour/dirt proximity, not measured material/moisture/physicalrelief.','method':'project_CC0_grain_plus_local_authored_colour; no reference-photo pixels or external generation'}
    index=len(model.doc['materials']);model.doc['materials'].append(material)
    groups[concrete]=[face for face in old if not selected(face)]
    groups[index]=faces
    return index
