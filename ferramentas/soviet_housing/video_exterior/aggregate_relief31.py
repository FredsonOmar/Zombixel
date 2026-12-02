"""Authored, bounded stone-normal facets; no source-photo pixels or displacement."""
import math,random
import numpy as np
from PIL import Image,ImageFilter


def paint(height,points,center,elevation,stone_id):
    """Rasterize a continuous irregular tent inside the existing star polygon.

    Independent seed preserves the existing color/layout random stream. Boundary
    heights differ per vertex; fan triangles share values and remain continuous.
    Wrapped copies have the same seed, center offset and corner heights.
    """
    rng=random.Random(3149471+stone_id)
    corners=[float(elevation-rng.uniform(12,32)) for _ in points]
    peak=float(elevation+rng.uniform(12,26))
    cx,cy=center
    left=max(0,math.floor(min(x for x,y in points)))
    top=max(0,math.floor(min(y for x,y in points)))
    right=min(height.width,math.ceil(max(x for x,y in points))+1)
    bottom=min(height.height,math.ceil(max(y for x,y in points))+1)
    if right<=left or bottom<=top:return
    yy,xx=np.mgrid[top:bottom,left:right];xx=xx+.5;yy=yy+.5
    data=np.array(height.crop((left,top,right,bottom)))
    for i,(bx,by) in enumerate(points):
        cx2,cy2=points[(i+1)%len(points)]
        den=(by-cy2)*(cx-cx2)+(cx2-bx)*(cy-cy2)
        if abs(den)<1e-12:continue
        u=((by-cy2)*(xx-cx2)+(cx2-bx)*(yy-cy2))/den
        v=((cy2-cy)*(xx-cx2)+(cx-cx2)*(yy-cy2))/den
        w=1-u-v;mask=(u>=-1e-9)&(v>=-1e-9)&(w>=-1e-9)
        field=u*peak+v*corners[i]+w*corners[(i+1)%len(points)]
        data[mask]=np.uint8(np.clip(np.rint(field[mask]),0,255))
    height.paste(Image.fromarray(data),(left,top))


def normal(height):
    # Existing blur/height-to-world scale retained. Periodic derivative avoids a
    # one-sided derivative at tile boundaries; does not add true self-shadow.
    h=np.asarray(height.filter(ImageFilter.GaussianBlur(.8)),dtype=np.float64)/255
    step=2.0/height.width
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.0065/(2*step)
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.0065/(2*step)
    n=np.stack((-dx,-dy,np.ones_like(h)),axis=2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    return Image.fromarray(np.uint8(np.clip((n*.5+.5)*255,0,255)))
