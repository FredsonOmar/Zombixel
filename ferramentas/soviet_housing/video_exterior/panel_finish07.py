"""Original localized paint losses, never source-photo pixels or raised chip cards."""
import random,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

def primary_panel_losses(pixels,aged):
    height,width=pixels.shape[:2]
    mask=Image.new('L',(width,height),0);draw=ImageDraw.Draw(mask)
    rng=random.Random(71029)
    # Local x within the primary entrance. Painting is restricted to its two
    # front sheet panels; asymmetry follows the visible reference, not a grid.
    patches=((1.05,2.35,.10,.20,9),(1.15,1.95,.065,.15,5),(.98,2.65,.055,.11,4),(-1.17,.17,.11,.16,7),(1.12,.12,.10,.15,6))
    def uv(x,y):return ((1+(x+1.5)/3)*width/3,(3.3-y)/3.3*height)
    scale=1.0 if aged else .24
    for cx,cy,rx,ry,count in patches:
        for _ in range(count if aged else max(1,count//3)):
            x=cx+rng.uniform(-rx*.55,rx*.55);y=cy+rng.uniform(-ry*.65,ry*.65)
            ax=rx*rng.uniform(.25,.65)*scale;ay=ry*rng.uniform(.25,.8)*scale
            points=[]
            for j in range(18):
                angle=math.tau*j/18;rad=rng.uniform(.42,1.10)
                points.append(uv(x+math.cos(angle)*ax*rad,y+math.sin(angle)*ay*rad))
            draw.polygon(points,fill=rng.randint(195,255))
    # Restrict coverage to primary third, front panel extents and below its rail.
    xs=(np.mod((np.arange(width)+.5)/width*3,1)*3-1.5)[None,:]
    ys=(3.3-(np.arange(height)+.5)/height*3.3)[:,None]
    index=np.floor((np.arange(width)+.5)/width*3)[None,:]
    eligible=(index==1)&(np.abs(xs)>.85)&(np.abs(xs)<1.31)&(ys<2.94)&(ys>0)
    loss=np.asarray(mask.filter(ImageFilter.GaussianBlur(.45)),dtype=np.float32)/255
    loss*=eligible
    exposed=np.array((150,145,125),dtype=np.float32)
    return pixels*(1-loss[:,:,None])+exposed*loss[:,:,None]
