"""Original heterogeneous clast-layout study; no reference pixels or displacement.

The palette, tile scale and height range are inherited. Count/aspect/size and
rotation are artistic proposals; they do not identify the video's real material.
"""
import math
import random
from PIL import ImageDraw

PALETTE=((101,81,59),(131,105,73),(170,135,89),(184,153,110),(140,115,84),(112,89,62))

def paint(albedo,height,aged):
    if albedo.size!=height.size or albedo.width!=1024:
        raise ValueError('Grain46 requires matched 1024 square maps')
    rng=random.Random(9471)
    color_draw=ImageDraw.Draw(albedo);height_draw=ImageDraw.Draw(height)
    size=albedo.width
    for _ in range(1900):
        x,y=rng.randrange(size),rng.randrange(size)
        radius=rng.choices((rng.uniform(2,5),rng.uniform(8,17),rng.uniform(19,32)),(18,52,30))[0]
        aspect=rng.uniform(.32,.78)
        rotation=rng.uniform(0,math.tau);co,si=math.cos(rotation),math.sin(rotation)
        sides=rng.randint(6,10);points=[]
        for j in range(sides):
            angle=j*math.tau/sides;r=radius*rng.uniform(.62,1.18)
            u,v=math.cos(angle)*r,math.sin(angle)*r*aspect
            points.append((x+co*u-si*v,y+si*u+co*v))
        tone=PALETTE[rng.randrange(len(PALETTE))]
        if not aged:tone=tuple(min(255,c+10) for c in tone)
        elevation=rng.randint(110,218)
        # Periodic copies use actual extrema of the rotated polygon.
        xs=[0]+([size] if min(p[0] for p in points)<0 else [])+([-size] if max(p[0] for p in points)>=size else [])
        ys=[0]+([size] if min(p[1] for p in points)<0 else [])+([-size] if max(p[1] for p in points)>=size else [])
        for ox in xs:
            for oy in ys:
                shifted=[(px+ox,py+oy) for px,py in points]
                color_draw.polygon(shifted,fill=tone)
                height_draw.polygon(shifted,fill=elevation)
