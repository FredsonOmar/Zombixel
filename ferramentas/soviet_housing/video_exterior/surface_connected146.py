"""146 authored connected ledges with rough boundaries; not photographed depth."""
import numpy as np
from PIL import Image


def signed_polygon(x,y,vertices):
    inside=np.zeros(x.shape,bool);nearest=np.full(x.shape,np.inf)
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;u=np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0,1);nearest=np.minimum(nearest,np.hypot(x-(ax+u*dx),y-(ay+u*dy)));crosses=(ay>y)!=(by>y)
        if by!=ay:inside^=crosses&(x<ax+(y-ay)*(bx-ax)/(by-ay))
    return np.where(inside,nearest,-nearest)


def layers(shape,c):
    rng=np.random.default_rng(c['macro_seed']);n,m=shape
    def noise(size):return np.asarray(Image.fromarray(rng.random((size,size)).astype('<f4')).resize((m,n),Image.Resampling.BILINEAR),dtype=float)-.5
    # Boundary jitter, not noise height slabs. Both ledges share the same rough
    # boundary field; shapes are explicit artistic normalized polygons.
    jitter=c['boundary_jitter']*(.7*noise(37)+.3*noise(89));xx,yy=np.meshgrid(np.linspace(0,1,m),np.linspace(0,1,n));masks=[]
    for vertices in c['ledge_polygons']:
        distance=signed_polygon(xx,yy,vertices)+jitter;weight=np.clip(.5+distance/c['edge_width'],0,1);masks.append(weight*weight*(3-2*weight))
    macro=c['first_height']*masks[0]+c['second_height']*masks[1];return macro,masks[0],masks[1]


def compose(original,substrate,c):
    base=4.5+substrate.astype(float);residual=original[:,:,2].astype(float)-base;control=base+c['grain_gain']*residual;macro,a,b=layers(substrate.shape,c);return control.astype('<f4'),(control+macro).astype('<f4'),macro,a,b
