"""Nonrepeating facade/door base-color atlas; UV0 normal mapping is untouched.
No photo pixels. Baked cosmetic exposure is art direction, not physical simulation.
"""
import numpy as np
from PIL import Image,ImageFilter
from materials import cached_texture

WALL_WIDTH=72.0
WALL_HEIGHT=16.1
ENTRANCES=(-16.5,7.5,22.5)


def uv_wall(p,n):
    if abs(n[0])>.45:
        s=(54 if p[0]<0 else 63)+p[2]+4.5
    else:s=p[0]+27
    return (s/WALL_WIDTH,(WALL_HEIGHT-p[1])/WALL_HEIGHT)


def uv_door(p,n):
    door=min(range(3),key=lambda i:abs(p[0]-ENTRANCES[i]))
    x=p[0]-ENTRANCES[door]
    return ((door+(x+1.5)/3)/3,(3.3-p[1])/3.3)


def grain_sample(image,x,y,tile):
    data=np.asarray(image.convert('RGB'))
    ix=np.floor(np.mod(x/tile,1)*image.width).astype(np.int32)%image.width
    iy=np.floor(np.mod(y/tile,1)*image.height).astype(np.int32)%image.height
    return data[iy,ix].astype(np.float32)


def wall_atlas(m,material,image,aged):
    width,height=8192,2048
    s=(np.arange(width,dtype=np.float32)+.5)*WALL_WIDTH/width
    x=np.where(s<54,s-27,np.mod(s-54,9)-4.5)[None,:]
    y=(WALL_HEIGHT-(np.arange(height,dtype=np.float32)+.5)*WALL_HEIGHT/height)[:,None]
    sample=grain_sample(image,x,y,2.0)
    front=s[None,:]<54
    # Per-panel exposure changes are restrained; continuous normal grain remains.
    rng=np.random.default_rng(731)
    panel=rng.uniform(-.055,.035,(6,25)).astype(np.float32)
    ix=np.minimum(np.floor(s/3).astype(int),24)
    iy=np.minimum(np.maximum(np.floor((y[:,0]-.55)/2.7).astype(int),0),5)
    variation=panel[iy[:,None],ix[None,:]]
    low=Image.fromarray(np.uint8(rng.uniform(0,255,(48,192))),'L').resize((width,height),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(16))
    field=(np.asarray(low,dtype=np.float32)/255-.5)*(.14 if aged else .04)
    factor=np.ones((height,width),dtype=np.float32)+variation*(1 if aged else .5)+field
    stains=np.zeros((height,width),dtype=np.float32)
    # Sparse specific sill runoff, not a stripe below every identical window.
    for bay,floor,side,length,amount in ((2,1,-1,.92,.21),(3,3,1,1.28,.17),(7,2,1,.80,.24),(11,4,-1,1.05,.19),(14,1,1,.75,.22),(15,3,-1,1.30,.16),(6,4,1,.83,.20),(10,2,-1,.95,.18)):
        center=-25.5+bay*3+side*.58
        sill=.55+floor*2.7+(.79 if bay==11 else 1.25+1.475-1.25/2 if bay==10 else .60)
        below=sill-y
        vertical=np.clip(1-below/length,0,1)*((below>0)&(below<length))
        horizontal=np.exp(-((x-center)/(.11+.12*np.clip(below/length,0,1)))**2)
        stains+=amount*horizontal*vertical*front
    # A few repaired panel borders and splash exposure near the base.
    for center,bottom,length in ((-18,2.3,1.1),(3,6.3,.8),(15,9.1,.65)):
        stains+=.08*np.exp(-((x-center)/.12)**2)*np.exp(-((y-bottom)/(length*.6))**2)*front
    damp=.14*np.exp(-((y-1.08)/.38)**2)*(.55+.45*np.sin(s[None,:]*.28+.7)**2)
    top=.07*np.exp(-((y-13.85)/.32)**2)
    factor-=(stains+damp+top)*(1 if aged else .25)
    factor=np.clip(factor,.63,1.06)
    base=sample*factor[:,:,None]
    # Repairs follow panel seams, not a decorative ring around every window.
    # Irregular brush/patch boundaries stay on the wall rather than projecting
    # separate sheets. No video pixels or fake shadow are baked into this field.
    repair=np.zeros((height,width),dtype=np.float32)
    zone=np.clip((x-2.8)/.35,0,1)*np.clip((12.2-x)/.35,0,1)*front
    for i,center in enumerate((3.0,6.0,9.0,12.0)):
        offset=.025*np.sin(y*8.1+i*2.7)+.018*np.sin(y*19.3+i)
        half=.105+.025*np.sin(y*3.2+i)+.014*np.sin(y*21.5+i*.7)
        strip=np.clip((half-np.abs(x-center-offset))/.025,0,1)
        application=.45+.55*(.5+.5*np.sin(y*.85+i*1.7))
        repair=np.maximum(repair,strip*zone*application)
    for i,center in enumerate((3.25,5.95,8.65,11.35,14.05)):
        offset=.035*np.sin(x*3.4+i)+.018*np.sin(x*13.1+i*2)
        half=.13+.032*np.sin(x*5.8+i)+.016*np.sin(x*17.4-i)
        stagger=((x>=3)&(x<6))|((x>=9)&(x<12))
        strip=np.clip((half-np.abs(y-center-1.25*stagger-offset))/.025,0,1)
        application=.40+.60*(.5+.5*np.sin(x*.75+i*2.1))
        repair=np.maximum(repair,strip*zone*application)
    # An asymmetric repaired lintel and one jamb, not identical complete frames.
    for cx,cy,sx,sy in ((7.5,8.40,.78,.17),(6.82,7.65,.13,.73),(4.5,5.58,.74,.12)):
        edge=.02*np.sin(y*18+x*9)
        patch=np.clip((sx+edge-np.abs(x-cx))/.035,0,1)*np.clip((sy-edge-np.abs(y-cy))/.035,0,1)
        repair=np.maximum(repair,patch*zone)
    mortar=np.array((120,112,94) if aged else (143,136,117),dtype=np.float32)
    # Retain low-contrast mineral grain; the repaired region is less chromatic.
    mortar_field=mortar+(sample.mean(axis=2,keepdims=True)-120)*.20
    strength=repair*.88
    final=np.uint8(np.clip(base*(1-strength[:,:,None])+mortar_field*strength[:,:,None],0,255))
    atlas=Image.fromarray(final,'RGB')
    from patch_finish13 import apply_wall_repairs
    atlas=apply_wall_repairs(atlas,aged)
    from head_repair34 import apply as apply_broad_head_repair
    atlas=apply_broad_head_repair(atlas,aged)
    from head_finish57 import apply as apply_combined_head57
    atlas=apply_combined_head57(atlas,base,aged)
    texture=cached_texture(m,'facade_nonrepeating_exposure_atlas',atlas)
    m.doc['materials'][material]['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':1}
    m.doc['materials'][material].setdefault('extras',{})['finish_scope']='original nonrepeating exposure atlas; UV1 base color only, UV0 normal/roughness unchanged'
    m.doc['materials'][material]['extras']['repair_treatment']='irregular flush seam bands in base-color atlas, no raised window rings'


def door_atlas(m,material,image,aged):
    width,height=3072,2048
    u=(np.arange(width,dtype=np.float32)+.5)/1024
    door=np.floor(u).astype(int)
    x=(np.mod(u,1)*3-1.5)[None,:]
    y=(3.3-(np.arange(height,dtype=np.float32)+.5)*3.3/height)[:,None]
    world_x=x+np.asarray(ENTRANCES,dtype=np.float32)[door][None,:]
    sample=grain_sample(image,world_x,y,1.0)
    # Open leaf at 48 degrees, matching the existing static hinge transform.
    pull_x=-.655+1.19*np.cos(np.deg2rad(48))-.055*np.sin(np.deg2rad(48))
    hand=np.exp(-((x-pull_x)/.105)**2-((y-1.65)/.22)**2)
    bottom=np.exp(-((y-.79)/.055)**2)*np.exp(-(x/.65)**8)
    edge=np.exp(-((np.abs(x)-.65)/.027)**2)*np.exp(-((y-1.65)/1.05)**6)
    wear=np.clip(hand*.72+bottom*.66+edge*.55,0,1)*(.72 if aged else .20)
    rng=np.random.default_rng(899)
    noise=rng.uniform(.55,1.0,(height,width)).astype(np.float32)
    wear*=noise
    exposed=np.array((125,119,100),dtype=np.float32)
    final=sample*(1-wear[:,:,None])+exposed*wear[:,:,None]
    from panel_finish07 import primary_panel_losses
    final=primary_panel_losses(final,aged)
    atlas=Image.fromarray(np.uint8(np.clip(final,0,255)),'RGB')
    from entry_finish17 import apply_entry_patina
    atlas=apply_entry_patina(atlas,aged)
    from entry_finish25 import apply as apply_broken_panel_losses
    atlas=apply_broken_panel_losses(atlas,aged)
    texture=cached_texture(m,'door_contact_wear_atlas',atlas)
    m.doc['materials'][material]['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':1}
    m.doc['materials'][material].setdefault('extras',{})['finish_scope']='contact wear plus broad irregular primary panel fading/paint loss; only UV1 albedo, no new physical relief or reconstructed shadow; return faces share inherited projected coordinates'
