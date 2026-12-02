"""Original cosmetic finishes informed by frame 03; no video pixels in maps.
The exposed aggregate is a procedural height/albedo approximation, not a scan.
"""
import random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from materials import add_surface,tinted_scan,cached_texture
from macro_fields import wall_atlas,door_atlas


def aggregate(model,aged):
    size=1024;rng=random.Random(9471)
    base=(138,115,83) if aged else (158,135,102)
    albedo=tinted_scan('concrete_floor_worn_001',base,.8).convert('RGB')
    height=Image.new('L',(size,size),72)
    color_draw=ImageDraw.Draw(albedo);height_draw=ImageDraw.Draw(height)
    palette=((101,81,59),(131,105,73),(170,135,89),(184,153,110),(140,115,84),(112,89,62))
    # A broad but bounded size distribution breaks the prior uniform grit.
    # Wrapping stones prevents additional hard cut-offs at repeating tile edges.
    for _ in range(4200):
        x,y=rng.randrange(size),rng.randrange(size)
        radius=rng.choices((rng.uniform(2.0,4.0),rng.uniform(5.0,12.0),rng.uniform(12.0,21.0)),(18,62,20))[0]
        sides=rng.randint(5,9); rotation=rng.uniform(0,6.28318530718)
        aspect=rng.uniform(.55,1.05); points=[]
        for i in range(sides):
            angle=rotation+i*6.28318530718/sides;r=radius*rng.uniform(.55,1.15)
            points.append((x+np.cos(angle)*r,y+np.sin(angle)*r*aspect))
        color=palette[rng.randrange(len(palette))]
        if not aged:color=tuple(min(255,c+10) for c in color)
        elevation=rng.randint(110,218)
        for ox in ((0,size) if x<radius*1.2 else (0,-size) if x>size-radius*1.2 else (0,)):
            for oy in ((0,size) if y<radius*1.2 else (0,-size) if y>size-radius*1.2 else (0,)):
                shifted=[(px+ox,py+oy) for px,py in points]
                color_draw.polygon(shifted,fill=color)
                height_draw.polygon(shifted,fill=elevation)
    albedo=albedo.filter(ImageFilter.GaussianBlur(.40))
    from facade_contrast30 import apply as compress_grain_contrast
    albedo=compress_grain_contrast(albedo)
    height=height.filter(ImageFilter.GaussianBlur(.8))
    h=np.asarray(height,dtype=np.float64)/255
    # Matched albedo/normal 2-unit grain; cosmetic relief, not surveyed depth.
    dy,dx=np.gradient(h*.0065,2.0/size)
    n=np.stack((-dx,-dy,np.ones_like(h)),axis=2);n/=np.linalg.norm(n,axis=2,keepdims=True)
    normal=Image.fromarray(np.uint8(np.clip((n*.5+.5)*255,0,255)),'RGB')
    mat=add_surface(model,'exposed_aggregate_facade','concrete_floor_worn_001',albedo=albedo,normal_strength=.85,roughness=.98,roughness_floor=.86)
    model.doc['materials'][mat]['normalTexture']['index']=cached_texture(model,'procedural_aggregate_normal_OpenGL',normal)
    wall_atlas(model,mat,albedo,aged)
    model.doc['materials'][mat]['extras']['finish_scope']='original aggregate with diffuse grain deviations compressed .60 about per-channel mean before UV1 exposure/repair atlas; UV0 normal/scale .85 and roughness unchanged29, no physical albedo reconstruction or geometry displacement'
    return mat


def teal(model,aged):
    color=(59,103,103) if aged else (63,115,115)
    image=tinted_scan('white_plaster_02',color,.55)
    draw=ImageDraw.Draw(image);rng=random.Random(1892)
    # Edge-localized losses; larger on the aged variant, never all-over noise.
    # Local clusters rather than a continuous border of equally spaced chips.
    for edge,center in ((0,173),(1,720),(2,405),(3,835))[:(4 if aged else 2)]:
        for _ in range(20 if aged else 4):
            p=max(0,min(1023,round(rng.gauss(center,38 if aged else 22))))
            depth=rng.randint(2,22 if aged else 7)
            x,y=((p,depth) if edge==0 else (p,1023-depth) if edge==1 else (depth,p) if edge==2 else (1023-depth,p))
            w=rng.uniform(2,9 if aged else 5); h=rng.uniform(3,16 if aged else 7)
            draw.polygon([(x-w,y),(x,y-h*.35),(x+w,y+1),(x+w*.35,y+h),(x-w*.6,y+h*.65)],fill=rng.choice(((122,108,88),(153,143,121),(86,90,80))))
    mat=add_surface(model,'blue_green_entrance_metal','white_plaster_02',albedo=image,normal_strength=.08,roughness=.78,roughness_floor=.64)
    door_atlas(model,mat,image,aged)
    return mat
