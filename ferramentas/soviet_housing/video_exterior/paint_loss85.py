"""Locally authored colour-only paintloss85. No photograph pixels consumed."""
import math
import numpy as np
from PIL import Image,ImageDraw
BASE=(59,103,103)
SIZE=1024


def uv(point):return ((float(point[0])-5.9)/3.2,(3.3-float(point[1]))/2.8)


def artwork():
    n=SIZE;mask=Image.new('L',(n,n),0);draw=ImageDraw.Draw(mask)
    rng=np.random.default_rng(85031)
    def ragged(cx,cy,rx,ry,count=23):
        points=[]
        for j in range(count):
            angle=2*math.pi*j/count;r=rng.uniform(.62,1.16)
            x=cx+math.cos(angle)*rx*r;y=cy+math.sin(angle)*ry*r
            points.append(((x-5.9)/3.2*n,(3.3-y)/2.8*n))
        draw.polygon(points,fill=255)
    # Irregular connected losses in visible right-side band; not a repeating decal.
    for x,y,rx,ry in ((8.44,2.50,.075,.115),(8.43,2.33,.070,.105),(8.39,2.13,.055,.090),(8.45,1.94,.066,.080),(8.43,1.55,.057,.105),(8.37,1.24,.038,.065),(8.43,.83,.080,.090),(6.61,.84,.072,.085)):
        ragged(x,y,rx,ry)
    for side,count in ((0,24),(1,37)):
        for i in range(count):
            x=rng.uniform(6.49,6.69) if side==0 else rng.uniform(8.31,8.53)
            y=rng.uniform(.78,2.66)
            ragged(x,y,rng.uniform(.006,.022),rng.uniform(.008,.032),13)
    yy,xx=np.mgrid[0:n,0:n];x=5.9+(xx+.5)/n*3.2;y=3.3-(yy+.5)/n*2.8
    allowed=(((x>6.44)&(x<6.72))|((x>8.28)&(x<8.55)))&(y>.72)&(y<2.73)
    coverage=np.array(mask)>0
    # Small interrupted holes retain flecks of blue within larger exposed patches.
    noise=rng.random((n,n));coverage&=noise>.075;coverage&=allowed
    result=np.empty((n,n,3),dtype=np.uint8);result[:]=BASE
    grain=rng.integers(-5,6,(n,n))
    substrate=np.clip(np.array((145,143,128))[None,None,:]+grain[:,:,None],0,255).astype(np.uint8)
    result[coverage]=substrate[coverage]
    return Image.fromarray(result,'RGB')
